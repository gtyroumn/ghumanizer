"""Reading input files (.txt, .pdf, .docx) and saving the result (.txt, .docx)."""
from __future__ import annotations

import re
from pathlib import Path

SUPPORTED = (".txt", ".pdf", ".docx", ".md")
FILE_FILTER = "Документи (*.pdf *.docx *.txt *.md);;PDF (*.pdf);;Word (*.docx);;Текст (*.txt *.md)"


def read_file(path: str | Path) -> str:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _read_pdf(path)
    if ext == ".docx":
        return _read_docx(path)
    if ext in (".txt", ".md"):
        raw = path.read_bytes()
        for enc in ("utf-8-sig", "cp1251", "utf-16"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", "replace")
    if ext == ".doc":
        raise ValueError("err.doc_old")
    raise ValueError(f"err.unsupported|{ext}")


def _read_pdf(path: Path) -> str:
    import pymupdf

    paragraphs = []
    with pymupdf.open(path) as doc:
        for page in doc:
            for block in page.get_text("blocks", sort=True):
                if block[6] != 0:  # image block
                    continue
                text = block[4].strip()
                if text:
                    paragraphs.append(_unwrap(text))
    text = "\n\n".join(paragraphs)
    if not text.strip():
        raise ValueError("err.pdf_scan")
    return text


def _unwrap(block: str) -> str:
    """Join lines broken by the PDF layout; remove hyphenation at line ends."""
    block = re.sub(r"(\w)[-\u00ad]\n(\w)", r"\1\2", block)
    return re.sub(r"\s*\n\s*", " ", block)


def _read_docx(path: Path) -> str:
    import docx

    d = docx.Document(str(path))
    parts = []
    body = d.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            parts.append("".join(t.text or "" for t in child.iter() if t.tag.endswith("}t")))
        elif tag == "tbl":
            for row in child.iter():
                if row.tag.endswith("}tr"):
                    cells = []
                    for cell in row.iter():
                        if cell.tag.endswith("}tc"):
                            cells.append("".join(t.text or "" for t in cell.iter() if t.tag.endswith("}t")).strip())
                    parts.append(" | ".join(c for c in cells if c))
    text = "\n".join(parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def save_text(path: str | Path, text: str) -> None:
    path = Path(path)
    if path.suffix.lower() == ".docx":
        import docx
        from docx.shared import Pt

        d = docx.Document()
        style = d.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)
        for para in re.split(r"\n", text):
            d.add_paragraph(para)
        d.save(str(path))
    else:
        path.write_text(text, encoding="utf-8")
