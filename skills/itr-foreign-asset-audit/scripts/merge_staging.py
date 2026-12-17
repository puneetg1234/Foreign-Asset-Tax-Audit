#!/usr/bin/env python3
"""Merge the CSVs written by parallel extraction units into the canonical
02_data/ files, and report every row two units disagree on.

Each unit (subagent or sequential step) writes its rows to its own folder:
  02_data/staging/<UNIT_ID>/<template>.csv     e.g. staging/X-ITR-1/itr_reported.csv
The template names and headers are the files in templates/. Anything else in a
unit folder (extraction_log.md, raw/, itr_flat_*.csv) is ignored here.

Usage
  python merge_staging.py --staging 02_data/staging --out 02_data
      [--templates <skill>/templates]

What it does, per template:
  1. checks each staging file's header against the template (same set of
     columns, any order); a file with missing or extra columns is skipped and
     reported as an error;
  2. reads the units in sorted folder order and the rows in file order;
  3. drops rows that duplicate an earlier row. Two rows are duplicates when
     every column except source/source_doc/notes is equal, comparing numbers
     by value (50 = 50.00); their different sources are joined with " | ";
  4. flags rows that share a key with an earlier row but differ in a value
     (keys below). The first row is kept; every version goes to
     merge_conflicts.csv with the unit it came from;
  5. writes <out>/<template>.csv in template column order, for every template
     that at least one unit wrote.

Exit status: 0 clean, 2 conflicts found, 1 errors (bad headers or files).
Conflicts must be resolved before Phase 4: correct or delete the wrong row in
its staging file and run the merge again. The merged files are generated;
never edit them by hand. Rows the main agent adds itself go in staging/MAIN/.

Standard library only.
"""
import argparse
import csv
import os
import sys

# Columns that identify one fact in each template. Two rows with the same key
# and different values are a conflict.
KEYS = {
    "acquisitions.csv": ["lot_id"],
    "sales.csv": ["sale_id"],
    "dividends.csv": ["pay_date"],
    "interest.csv": ["date"],
    "fx_rates.csv": ["date"],
    "prices_cy.csv": ["cy"],
    "residency.csv": ["fy"],
    "perquisites.csv": ["fy"],
    "itr_reported.csv": ["ay"],
    "itr_fa_entries.csv": ["ay", "table", "description", "acq_date"],
    "form67.csv": ["ay", "country"],
    "ais_foreign.csv": ["source", "period_type", "period", "info_type", "institution", "account_last4"],
}
SKIP_TEMPLATES = {"inventory.csv"}          # lives in 01_inputs/, not 02_data/
PROVENANCE = ("source", "source_doc", "notes")


def read_rows(path):
    """Header and rows of a CSV; blank and '#' lines are skipped."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return [], []
    reader = csv.reader(lines)
    header = [h.strip() for h in next(reader)]
    rows = []
    for raw in reader:
        raw = [c.strip() for c in raw] + [""] * (len(header) - len(raw))
        rows.append(dict(zip(header, raw)))
    return header, rows


def norm(v):
    v = (v or "").strip()
    try:
        f = float(v.replace(",", ""))
    except ValueError:
        return v.casefold()
    return repr(round(f, 6))


def fingerprint(row, fields):
    return tuple(norm(row.get(f)) for f in fields if f not in PROVENANCE)


def join_sources(a, b):
    parts = [p for p in (a or "").split(" | ") if p]
    for p in (b or "").split(" | "):
        if p and p not in parts:
            parts.append(p)
    return " | ".join(parts)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staging", required=True, help="folder holding one sub-folder per unit")
    ap.add_argument("--out", required=True, help="folder for the merged CSVs (normally 02_data)")
    ap.add_argument("--templates", default=os.path.join(here, "..", "templates"))
    a = ap.parse_args()

    if not os.path.isdir(a.staging):
        sys.exit(f"error: no staging folder {a.staging}")
    templates = {}
    for name in sorted(os.listdir(a.templates)):
        if name.endswith(".csv") and name not in SKIP_TEMPLATES:
            header, _ = read_rows(os.path.join(a.templates, name))
            templates[name] = header

    units = sorted(d for d in os.listdir(a.staging) if os.path.isdir(os.path.join(a.staging, d)))
    errors, conflicts, notes = [], [], []
    merged = {}       # template -> list of rows
    seen = {}         # template -> key -> (index in merged, unit, fingerprint)
    stats = {}        # template -> [read, duplicates]

    for unit in units:
        folder = os.path.join(a.staging, unit)
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if not (name.endswith(".csv") and os.path.isfile(path)):
                continue
            if name not in templates:
                notes.append(f"{unit}/{name}: not a template, ignored")
                continue
            fields = templates[name]
            try:
                header, rows = read_rows(path)
            except (OSError, UnicodeDecodeError, csv.Error) as e:
                errors.append(f"{unit}/{name}: unreadable ({e})")
                continue
            if not header:
                continue
            missing = [f for f in fields if f not in header]
            extra = [h for h in header if h not in fields]
            if missing or extra:
                errors.append(f"{unit}/{name}: header differs from templates/{name}"
                              + (f"; missing {missing}" if missing else "")
                              + (f"; extra {extra}" if extra else "") + " -- file skipped")
                continue
            out = merged.setdefault(name, [])
            index = seen.setdefault(name, {})
            st = stats.setdefault(name, [0, 0])
            key_cols = KEYS.get(name)
            for row in rows:
                st[0] += 1
                fp = fingerprint(row, fields)
                key = tuple(norm(row.get(k)) for k in key_cols) if key_cols else fp
                if key not in index:
                    index[key] = (len(out), unit, fp)
                    out.append({f: row.get(f, "") for f in fields})
                    continue
                pos, first_unit, first_fp = index[key]
                kept = out[pos]
                if fp == first_fp:
                    st[1] += 1
                    for col in PROVENANCE:
                        if col in fields and col != "notes":
                            kept[col] = join_sources(kept.get(col), row.get(col))
                    continue
                if not any(c["template"] == name and c["key"] == " / ".join(key) and c["unit"] == first_unit
                           for c in conflicts):
                    conflicts.append({"template": name, "key": " / ".join(key), "unit": first_unit,
                                      "kept": "yes", "row": " , ".join(f"{f}={kept.get(f, '')}" for f in fields)})
                conflicts.append({"template": name, "key": " / ".join(key), "unit": unit, "kept": "no",
                                  "row": " , ".join(f"{f}={row.get(f, '')}" for f in fields)})

    os.makedirs(a.out, exist_ok=True)
    for name, rows in merged.items():
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(templates[name])
            for r in rows:
                w.writerow([r.get(f, "") for f in templates[name]])
    with open(os.path.join(a.out, "merge_conflicts.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["template", "key", "unit", "kept", "row"])
        w.writeheader()
        w.writerows(conflicts)

    print(f"Units: {', '.join(units) or '(none)'}")
    for name in sorted(merged):
        read, dups = stats[name]
        print(f"  {name}: {read} rows read, {dups} duplicates dropped, {len(merged[name])} written")
    for n in notes:
        print(f"  note: {n}")
    n_conf = len({(c['template'], c['key']) for c in conflicts})
    for e in errors:
        print(f"ERROR: {e}")
    if n_conf:
        print(f"UNRESOLVED CONFLICTS: {n_conf} key(s); see {os.path.join(a.out, 'merge_conflicts.csv')}. "
              "Fix the staging rows and merge again before Phase 4.")
    if errors:
        sys.exit(1)
    if n_conf:
        sys.exit(2)
    print("Clean merge.")


if __name__ == "__main__":
    main()
