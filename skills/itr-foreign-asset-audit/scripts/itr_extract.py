#!/usr/bin/env python3
"""Flatten an Indian income-tax document in JSON or XML — a return, an AIS/TIS
download, a Form 67 — into path/value rows, and summarise the parts that
matter for a foreign-asset audit.

Usage
  python itr_extract.py ITR2_AY2023-24.json --out 02_data/
  python itr_extract.py return.xml --out 02_data/ --label 2016-17
  python itr_extract.py AIS_FY2023-24.json --out 02_data/ --label ais_2023-24
  python itr_extract.py Form67_AY2025-26.json --out 02_data/ --label form67_2025-26

Outputs (in --out)
  itr_flat_<label>.csv     every leaf value with its path
  itr_sections_<label>.md  assessment year, form, residential status and
                           filing details where present, then every leaf under
                           foreign-related keys (Schedule FA, FSI, TR, OS
                           dividends, CG, perquisites)

Key names differ between years, forms and utilities, so the summary matches on
keywords; read it and map the figures into itr_reported.csv yourself.

PDF returns: read them with the agent's Read tool (page ranges). If the
optional `pypdf` package is installed, `--pdf-text` dumps their raw text.
Standard library otherwise. The return is personal data: keep the outputs in
the local workspace.
"""
import argparse
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

FOREIGN_KEYS = [
    ("Schedule FA (foreign assets)", r"schedulefa|schfa|foreignasset|dtlsforeign|detailsforiegn|detailsforeign|"
                                    r"foreigndepository|foreigncustodial|foreignequity|signingauth|outsideindia"),
    ("Schedule FSI (foreign-source income)", r"schedulefsi|schfsi|fsi"),
    ("Schedule TR (tax relief / FTC)", r"scheduletr|schtr|taxrelief|taxpaidoutside|form67|section90|sec90"),
    ("Dividends", r"dividend"),
    ("Capital gains", r"schedulecg|capgain|capitalgain|ltcg|stcg|shorttermcap|longtermcap"),
    ("Perquisites / ESOP", r"perquisite|esop|17\(2\)|sec17_2|specifiedsecurity"),
    ("Schedule AL (assets and liabilities)", r"scheduleal|schal|assetliab"),
    ("Form 67 (foreign income and tax credit)", r"form67|foreigntaxcredit|reliefclaimed|reliefu/?s|taxpaid"),
    ("AIS: foreign remittances, TCS on LRS, SFT", r"remittance|15cc|206c|tcs|lrs|sft|foreignasset|fai"),
]
HEADER_KEYS = [
    ("Assessment year", r"assessmentyear|assessmentyr|\bay\b"),
    ("Form", r"formname|itrform|\bform\b"),
    ("Residential status", r"residentialstatus|resstatus|residenti"),
    ("Filing details", r"filingdate|dateoffiling|returnfiletype|filingsection|ackno|acknowledg|"
                       r"originalorrevised|receiptno"),
]


def flatten_json(node, path, out):
    if isinstance(node, dict):
        for k, v in node.items():
            flatten_json(v, f"{path}/{k}" if path else str(k), out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            flatten_json(v, f"{path}[{i}]", out)
    else:
        out.append((path, "" if node is None else str(node)))


def local(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag.split(":")[-1]


def flatten_xml(elem, here, out):
    """Flatten elem, whose own path (name and any index) is `here`."""
    for k, v in elem.attrib.items():
        out.append((f"{here}@{local(k)}", v))
    children = list(elem)
    if not children:
        out.append((here, (elem.text or "").strip()))
        return
    counts = {}
    for c in children:
        counts[local(c.tag)] = counts.get(local(c.tag), 0) + 1
    seen = {}
    for c in children:
        n = local(c.tag)
        if counts[n] > 1:
            i = seen.get(n, 0)
            seen[n] = i + 1
            flatten_xml(c, f"{here}/{n}[{i}]", out)
        else:
            flatten_xml(c, f"{here}/{n}", out)


def pdf_text(path):
    try:
        from pypdf import PdfReader  # optional
    except ImportError:
        sys.exit("PDF given: install pypdf for --pdf-text, or read the PDF with the agent's Read tool.")
    reader = PdfReader(path)
    if reader.is_encrypted:
        sys.exit("PDF is password-protected: ask the user to open it and save an unlocked copy.")
    return "\n".join(f"=== Page {i + 1} ===\n{p.extract_text() or ''}" for i, p in enumerate(reader.pages))


def guess_label(rows, filename):
    for p, v in rows:
        if re.search(r"assessmentyear", p, re.I) and re.fullmatch(r"\d{4}(-\d{2,4})?", v.strip()):
            y = int(v.strip()[:4])
            return f"{y}-{str(y + 1)[-2:]}"
    m = re.search(r"(20\d\d)[-_](\d\d)", filename)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    return os.path.splitext(os.path.basename(filename))[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", help="AY label for output names, e.g. 2016-17 (default: detected)")
    ap.add_argument("--pdf-text", action="store_true", help="dump raw text of a PDF (needs pypdf)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    ext = os.path.splitext(a.file)[1].lower()
    if ext == ".pdf":
        if not a.pdf_text:
            sys.exit("PDF given: read it with the agent's Read tool, or pass --pdf-text (needs pypdf).")
        label = a.label or guess_label([], a.file)
        out = os.path.join(a.out, f"itr_text_{label}.txt")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(pdf_text(a.file))
        print(f"Wrote {out}")
        return

    rows = []
    if ext == ".json":
        with open(a.file, encoding="utf-8-sig") as fh:
            flatten_json(json.load(fh), "", rows)
    elif ext == ".xml":
        root = ET.parse(a.file).getroot()
        flatten_xml(root, local(root.tag), rows)
    else:
        sys.exit("Unsupported file type: give a .json, .xml or .pdf return.")

    label = a.label or guess_label(rows, a.file)
    flat = os.path.join(a.out, f"itr_flat_{label}.csv")
    with open(flat, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "value"])
        w.writerows(rows)

    lines = [f"# Return summary: {os.path.basename(a.file)} (label {label})", "",
             f"{len(rows)} values in total. Paths are as found in the file; map them into itr_reported.csv.", ""]
    for title, pat in HEADER_KEYS + FOREIGN_KEYS:
        rx = re.compile(pat, re.I)
        hits = [(p, v) for p, v in rows if rx.search(p.replace("_", "")) and v != ""]
        lines.append(f"## {title} ({len(hits)})")
        if not hits:
            lines.append("- none found")
        for p, v in hits[:400]:
            lines.append(f"- `{p}` = {v}")
        if len(hits) > 400:
            lines.append(f"- ... {len(hits) - 400} more in {os.path.basename(flat)}")
        lines.append("")
    md = os.path.join(a.out, f"itr_sections_{label}.md")
    with open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"Wrote {flat} and {md}")


if __name__ == "__main__":
    main()
