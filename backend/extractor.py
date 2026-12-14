"""Extração de parágrafos e tabelas de PDF (PyMuPDF) e DOCX (python-docx).

O texto é normalizado para que diferenças apenas tipográficas (ligaduras,
aspas curvas, hifenização de fim de linha, espaços) não virem alterações
falsas — principalmente na comparação PDF × DOCX.
"""
import io
import re
import unicodedata

import docx

try:
    import pymupdf
except ImportError:  # PyMuPDF antigo
    import fitz as pymupdf

_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
_PUNCT = {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "­": "", " ": " "}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    for src, dst in {**_LIGATURES, **_PUNCT}.items():
        text = text.replace(src, dst)
    return " ".join(text.split())


def join_lines(raw: str) -> str:
    """Junta as linhas de um bloco, desfazendo a hifenização de fim de linha."""
    out = ""
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        if out.endswith("-") and line[:1].islower():
            out = out[:-1] + line
        elif out:
            out += " " + line
        else:
            out = line
    return normalize(out)


def extract(filename: str, data: bytes) -> dict:
    """Detecta o formato pelo conteúdo (magic bytes), não só pela extensão."""
    name = (filename or "").lower()
    if data[:4] == b"%PDF":
        return extract_pdf(data)
    if data[:2] == b"PK":
        return extract_docx(data)
    if data[:4] == b"\xd0\xcf\x11\xe0":
        raise ValueError("Arquivo .doc antigo não é suportado. Salve como .docx ou PDF e tente de novo.")
    if name.endswith(".pdf"):
        return extract_pdf(data)
    if name.endswith(".docx"):
        return extract_docx(data)
    raise ValueError("Formato não suportado. Use PDF ou DOCX.")


def _meta(fmt, paragraphs, tables, pages=None, warnings=None):
    words = sum(len(p["text"].split()) for p in paragraphs)
    words += sum(len((c or "").split()) for t in tables for row in t for c in row)
    return {
        "format": fmt, "pages": pages, "paragraphs": len(paragraphs),
        "tables": len(tables), "words": words, "warnings": warnings or [],
    }


def _clean_table(rows):
    rows = [[normalize(c or "") for c in row] for row in rows]
    while rows and not any(rows[-1]):
        rows.pop()
    width = max((len(r) for r in rows), default=0)
    while width and all(len(r) < width or not r[width - 1] for r in rows):
        width -= 1
    return [r[:width] for r in rows if any(r[:width])]


def extract_pdf(data: bytes) -> dict:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise ValueError("Não foi possível abrir o PDF. O arquivo pode estar corrompido.")
    with doc:
        if doc.needs_pass:
            raise ValueError("Este PDF está protegido por senha. Remova a senha e tente de novo.")
        pages = len(doc)
        per_page = []  # lista de (texto, eh_borda) por página
        tables = []
        for page in doc:
            table_rects = []
            try:
                for t in page.find_tables().tables:
                    rows = _clean_table(t.extract())
                    if rows:
                        tables.append(rows)
                    table_rects.append(pymupdf.Rect(t.bbox))
            except Exception:
                pass
            height = page.rect.height or 1
            blocks = []
            for b in page.get_text("blocks"):
                if b[6] != 0:
                    continue
                rect = pymupdf.Rect(b[:4])
                if any(rect.intersects(r) for r in table_rects):
                    continue
                edge = rect.y0 < 0.08 * height or rect.y1 > 0.92 * height
                for chunk in re.split(r"\n\s*\n", b[4]):
                    text = join_lines(chunk)
                    if text:
                        blocks.append((rect.y0, rect.x0, text, edge))
            blocks.sort(key=lambda item: (round(item[0] / 12), item[1]))
            per_page.append([(text, edge) for _, _, text, edge in blocks])

    # Cabeçalhos/rodapés repetidos (e números de página) não são conteúdo:
    # sem removê-los, cada página vira um parágrafo "alterado" no diff.
    repeated = set()
    if pages >= 2:
        counts = {}
        for blocks in per_page:
            seen = {re.sub(r"\d+", "#", text) for text, edge in blocks if edge}
            for pattern in seen:
                counts[pattern] = counts.get(pattern, 0) + 1
        threshold = max(2, (pages + 1) // 2)
        repeated = {p for p, n in counts.items() if n >= threshold}

    paragraphs = []
    for blocks in per_page:
        for text, edge in blocks:
            if edge and re.sub(r"\d+", "#", text) in repeated:
                continue
            if edge and re.fullmatch(r"(p[aá]gina\s*)?\d+(\s*(de|/)\s*\d+)?", text, re.IGNORECASE):
                continue
            paragraphs.append({"text": text, "kind": "text"})

    warnings = []
    if not paragraphs and not tables:
        warnings.append(
            "Nenhum texto foi extraído. Se o PDF for escaneado (imagem), "
            "o DocDiff não faz OCR e a comparação ficará vazia."
        )
    return {
        "paragraphs": paragraphs, "tables": tables,
        "meta": _meta("pdf", paragraphs, tables, pages=pages, warnings=warnings),
    }


def _docx_table(table, out):
    rows = []
    for row in table.rows:
        cells, seen = [], set()
        for cell in row.cells:
            # Células mescladas repetem o mesmo _tc: sem deduplicar, o
            # texto do cabeçalho aparece duplicado em todas as colunas.
            if id(cell._tc) in seen:
                cells.append("")
            else:
                seen.add(id(cell._tc))
                cells.append(normalize(cell.text))
            for nested in cell.tables:
                _docx_table(nested, out)
        rows.append(cells)
    rows = _clean_table(rows)
    if rows:
        out.append(rows)


def extract_docx(data: bytes) -> dict:
    try:
        d = docx.Document(io.BytesIO(data))
    except Exception:
        raise ValueError("Não foi possível abrir o DOCX. O arquivo pode estar corrompido.")
    paragraphs = []
    for p in d.paragraphs:
        text = normalize(p.text)
        if not text:
            continue
        style = (p.style.name if p.style else "") or ""
        if re.match(r"(heading|t[ií]tulo|title)", style, re.IGNORECASE):
            kind = "heading"
        elif re.match(r"(list|lista)", style, re.IGNORECASE):
            kind = "list"
        else:
            kind = "text"
        paragraphs.append({"text": text, "kind": kind})
    tables = []
    for t in d.tables:
        _docx_table(t, tables)
    warnings = []
    if not paragraphs and not tables:
        warnings.append("Nenhum texto foi encontrado no documento.")
    return {
        "paragraphs": paragraphs, "tables": tables,
        "meta": _meta("docx", paragraphs, tables, warnings=warnings),
    }
