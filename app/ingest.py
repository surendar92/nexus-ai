"""Turn a file into overlapping text chunks that remember where they came from."""
from pathlib import Path

from docx import Document
from pypdf import PdfReader

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}


def extract_pages(path: Path) -> list[tuple[int, str]]:
    """Return (page_number, text) pairs. Only PDFs have real pages; others are page 1."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return [(i, page.extract_text() or "") for i, page in enumerate(PdfReader(path).pages, 1)]
    if ext == ".docx":
        return [(1, "\n".join(p.text for p in Document(str(path)).paragraphs))]
    if ext in {".txt", ".md"}:
        return [(1, path.read_text(encoding="utf-8", errors="ignore"))]
    raise ValueError(f"Unsupported file type: {ext}")


def chunk_text(text: str, size: int = 180, overlap: int = 30) -> list[str]:
    """Split into windows of `size` words; neighbours share `overlap` words."""
    words = text.split()
    chunks = []
    for start in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


def ingest(path: Path, filename: str) -> list[dict]:
    chunks = []
    for page, text in extract_pages(path):
        for piece in chunk_text(text):
            chunks.append({"source": filename, "page": page, "chunk": len(chunks), "text": piece})
    return chunks
