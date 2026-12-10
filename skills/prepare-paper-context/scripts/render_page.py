#!/usr/bin/env python3
"""Render PDF pages to PNG so an agent can look at typeset equations.

Claude Code can read a PDF page as an image directly. Other agents (Codex,
OpenCode, Antigravity) can usually view a PNG but not a PDF page, so the
Proofreader skills use this script to make one.

    python3 render_page.py paper.pdf 7            # -> paper-p7.png
    python3 render_page.py paper.pdf 7 9 --dpi 300 --out-dir /tmp/pages

Page numbers are 1-based, as printed by PDF viewers. Requires PyMuPDF
(`pip install pymupdf`).
"""

import argparse
import pathlib
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf", type=pathlib.Path)
    ap.add_argument("pages", type=int, nargs="+", help="1-based page numbers")
    ap.add_argument("--dpi", type=int, default=200, help="resolution (default 200)")
    ap.add_argument("--out-dir", type=pathlib.Path, default=None,
                    help="output directory (default: next to the PDF)")
    args = ap.parse_args()

    try:
        import pymupdf as fitz  # PyMuPDF >= 1.24
    except ImportError:
        try:
            import fitz  # older PyMuPDF
        except ImportError:
            fitz = None
    if fitz is None:
        print("PyMuPDF is not installed: pip install pymupdf", file=sys.stderr)
        return 1

    out_dir = args.out_dir or args.pdf.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(args.pdf)
    for n in args.pages:
        if not 1 <= n <= doc.page_count:
            print(f"page {n} out of range (1..{doc.page_count})", file=sys.stderr)
            return 1
        out = out_dir / f"{args.pdf.stem}-p{n}.png"
        doc[n - 1].get_pixmap(dpi=args.dpi).save(out)
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
