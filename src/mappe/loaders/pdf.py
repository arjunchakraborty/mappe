from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Tuple

from pypdf import PdfReader
from io import StringIO
from pdfminer.high_level import extract_text as pdfminer_extract_text


def read_pdf_text(pdf_path: str | Path, extractor: str = "pypdf") -> Tuple[str, List[str]]:
    """Extract full text and per-page texts from a PDF file.

    Returns a tuple of (full_text, page_texts).
    """
    path = Path(pdf_path)
    page_texts: List[str] = []
    if extractor == "pypdf":
        reader = PdfReader(str(path))
        for page in reader.pages:
            text = page.extract_text() or ""
            page_texts.append(text)
        full_text = "\n\n".join(page_texts)
        return full_text, page_texts
    elif extractor == "pdfminer":
        # pdfminer extracts whole-document text; per-page extraction requires more work.
        # Here we return full text and split per simple page markers if available.
        full_text = pdfminer_extract_text(str(path)) or ""
        # Fallback: we don't have exact per-page texts; return single item list to avoid duplication.
        page_texts = [full_text]
        return full_text, page_texts
    else:
        raise ValueError(f"Unsupported extractor: {extractor}")


def discover_pdfs(input_path: str | Path) -> List[Path]:
    """Return a list of PDF file paths for a file or directory input."""
    path = Path(input_path)
    if path.is_file() and path.suffix.lower() == ".pdf":
        return [path]
    if path.is_dir():
        # Recursively find PDFs under the top-level folder (case-insensitive extension)
        return sorted(p for p in path.rglob("*.[pP][dD][fF]") if p.is_file())
    return []


