from __future__ import annotations

from pathlib import Path
from typing import Literal

from docx import Document  # type: ignore
from pypdf import PdfReader  # type: ignore


SupportedExt = Literal[".txt", ".md", ".docx", ".pdf"]


class UnsupportedFileTypeError(Exception):
    """Raised when the input file type is not supported."""


def read_document(path: str | Path, encoding: str = "utf-8") -> str:
    """
    Read a document and return its plain-text content.

    Supported extensions:
        - .txt
        - .md
        - .docx
        - .pdf
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = file_path.suffix.lower()

    if ext in (".txt", ".md"):
        return _read_text(file_path, encoding)
    if ext == ".docx":
        return _read_docx(file_path)
    if ext == ".pdf":
        return _read_pdf(file_path)

    raise UnsupportedFileTypeError(
        f"Unsupported file type: {ext}. "
        "Supported: .txt, .md, .docx, .pdf"
    )


def _read_text(path: Path, encoding: str) -> str:
    return path.read_text(encoding=encoding, errors="ignore")


def _read_docx(path: Path) -> str:
    doc = Document(str(path))
    paragraphs: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def _read_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    texts: list[str] = []
    for page in reader.pages:
        # extract_text may return None
        page_text = page.extract_text() or ""
        page_text = page_text.strip()
        if page_text:
            texts.append(page_text)
    return "\n\n".join(texts)

