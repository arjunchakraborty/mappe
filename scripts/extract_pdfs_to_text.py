from __future__ import annotations

import sys
from pathlib import Path
from pypdf import PdfReader


def main() -> None:
    if len(sys.argv) not in (3, 4):
        print("Usage: extract_pdfs_to_text.py <input_dir> <output_file> [pypdf|pdfminer]")
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    output_file = Path(sys.argv[2])

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}")
        sys.exit(2)

    extractor = sys.argv[3] if len(sys.argv) == 4 else "pypdf"
    if extractor not in ("pypdf", "pdfminer"):
        print("Extractor must be 'pypdf' or 'pdfminer'")
        sys.exit(3)

    pdf_paths = sorted(input_dir.rglob("*.pdf"))
    output_file.parent.mkdir(parents=True, exist_ok=True)

    written = 0
    with open(output_file, "w", encoding="utf-8") as out:
        for pdf in pdf_paths:
            try:
                out.write(f"===== FILE: {pdf} =====\n")
                if extractor == "pypdf":
                    reader = PdfReader(str(pdf))
                    for page in reader.pages:
                        text = page.extract_text() or ""
                        out.write(text)
                        out.write("\n\n")
                else:
                    from pdfminer.high_level import extract_text as pdfminer_extract_text
                    text = pdfminer_extract_text(str(pdf)) or ""
                    out.write(text)
                    out.write("\n\n")
                written += 1
            except Exception as exc:
                out.write(f"[ERROR reading {pdf}: {exc}]\n")
                continue

    print(f"Found {len(pdf_paths)} PDFs; wrote {written} file(s) to {output_file}")


if __name__ == "__main__":
    main()
