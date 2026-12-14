#!/usr/bin/env python3
"""Merge PDFs into one file and shrink it for e-filing uploads (limit 5 MB per file).

Usage
  python compress_pdf.py out.pdf part1.pdf part2.pdf [--dpi 100] [--quality 60]

Engines, tried in order:
  1. pymupdf (pip install pymupdf): merges, downsamples images, removes unused objects.
     Some Windows machines block its compiled library ("Application Control
     policy"); the script then falls back automatically.
  2. pypdf (pip install pypdf): merges and compresses page streams, but can't
     downsample images, so scanned documents may stay large.

Password-protected inputs are refused. The user opens them and saves unlocked
copies first: the agent never types a PAN, date of birth or password.
"""
import argparse
import os
import sys

LIMIT_BYTES = 5 * 1024 * 1024


def refuse_protected(path):
    sys.exit(f"{path} is password-protected: ask the user to save an unlocked copy, then rerun.")


def merge_pymupdf(target, sources, dpi, quality):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # older pymupdf releases
    merged = fitz.open()
    for path in sources:
        doc = fitz.open(path)
        if doc.needs_pass:
            refuse_protected(path)
        merged.insert_pdf(doc)
    if hasattr(merged, "rewrite_images"):
        merged.rewrite_images(dpi_threshold=dpi + 10, dpi_target=dpi, quality=quality)
    merged.save(target, garbage=4, deflate=True)
    return merged.page_count, "pymupdf"


def merge_pypdf(target, sources):
    from pypdf import PdfReader, PdfWriter
    writer = PdfWriter()
    for path in sources:
        reader = PdfReader(path)
        if reader.is_encrypted:
            refuse_protected(path)
        for page in reader.pages:
            writer.add_page(page)
    for page in writer.pages:
        page.compress_content_streams()
    with open(target, "wb") as fh:
        writer.write(fh)
    return len(writer.pages), "pypdf"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("sources", nargs="+")
    ap.add_argument("--dpi", type=int, default=100, help="target image resolution (pymupdf only)")
    ap.add_argument("--quality", type=int, default=60, help="JPEG quality 1-100 (pymupdf only)")
    a = ap.parse_args()
    missing = [s for s in a.sources if not os.path.isfile(s)]
    if missing:
        sys.exit("Not found: " + ", ".join(missing))
    try:
        pages, engine = merge_pymupdf(a.target, a.sources, a.dpi, a.quality)
    except (ImportError, OSError):
        try:
            pages, engine = merge_pypdf(a.target, a.sources)
        except ImportError:
            sys.exit("Neither pymupdf nor pypdf is usable. Install one, or use another PDF tool the user trusts.")
    size = os.path.getsize(a.target)
    verdict = "fits the 5 MB limit" if size <= LIMIT_BYTES else "TOO LARGE: lower --dpi/--quality or split it"
    print(f"{a.target}: {pages} pages, {size / 1048576:.2f} MB via {engine} ({verdict})")


if __name__ == "__main__":
    main()
