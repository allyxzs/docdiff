"""Extração de parágrafos e tabelas de PDF (PyMuPDF) e DOCX (python-docx)."""
import io
import fitz  # PyMuPDF
import docx


def extract(filename: str, data: bytes) -> dict:
    name = filename.lower()
    if name.endswith(".pdf"):
        return extract_pdf(data)
    if name.endswith(".docx"):
        return extract_docx(data)
    raise ValueError("Formato não suportado. Use PDF ou DOCX.")


def extract_pdf(data: bytes) -> dict:
    paragraphs, tables = [], []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            table_rects = []
            try:
                for t in page.find_tables().tables:
                    rows = [[(c or "").strip() for c in row] for row in t.extract()]
                    tables.append(rows)
                    table_rects.append(fitz.Rect(t.bbox))
            except Exception:
                pass
            for b in page.get_text("blocks"):
                if b[6] != 0:
                    continue
                rect = fitz.Rect(b[:4])
                if any(rect.intersects(r) for r in table_rects):
                    continue
                text = " ".join(b[4].split())
                if text:
                    paragraphs.append(text)
    return {"paragraphs": paragraphs, "tables": tables}


def extract_docx(data: bytes) -> dict:
    d = docx.Document(io.BytesIO(data))
    paragraphs = [" ".join(p.text.split()) for p in d.paragraphs if p.text.strip()]
    tables = [[[c.text.strip() for c in row.cells] for row in t.rows] for t in d.tables]
    return {"paragraphs": paragraphs, "tables": tables}
