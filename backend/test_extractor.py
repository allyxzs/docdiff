import io

import docx
import pymupdf
import pytest

from extractor import extract, join_lines, normalize


def make_docx(build):
    d = docx.Document()
    build(d)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_normalize_typography():
    assert normalize("“citação” — ﬁnal  teste") == '"citação" - final teste'


def test_join_lines_undoes_hyphenation():
    assert join_lines("A informa-\nção completa") == "A informação completa"
    assert join_lines("bem-\nVindo") == "bem- Vindo"  # maiúscula: não junta


def test_docx_heading_and_merged_cells():
    def build(d):
        d.add_heading("Contrato", 1)
        d.add_paragraph("Texto corrido.")
        t = d.add_table(rows=2, cols=2)
        t.cell(0, 0).merge(t.cell(0, 1))
        t.cell(0, 0).text = "Cabeçalho único"
        t.cell(1, 0).text = "X"
        t.cell(1, 1).text = "10"

    r = extract("a.docx", make_docx(build))
    assert r["paragraphs"][0] == {"text": "Contrato", "kind": "heading"}
    assert r["tables"] == [[["Cabeçalho único", ""], ["X", "10"]]]
    assert r["meta"]["format"] == "docx"


def test_format_detected_by_content_not_extension():
    data = make_docx(lambda d: d.add_paragraph("Oi."))
    assert extract("renomeado.pdf", data)["meta"]["format"] == "docx"


def test_old_doc_and_unknown_format():
    with pytest.raises(ValueError, match=r"\.doc antigo"):
        extract("a.doc", b"\xd0\xcf\x11\xe0resto")
    with pytest.raises(ValueError, match="Formato não suportado"):
        extract("a.txt", b"texto puro")


def test_corrupt_docx():
    with pytest.raises(ValueError, match="corrompido"):
        extract("a.docx", b"PK\x03\x04lixo")


def make_pdf(pages):
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        for x, y, text in lines:
            page.insert_text((x, y), text)
    return doc.tobytes()


def test_pdf_headers_footers_and_page_numbers_are_dropped():
    pages = []
    for i in range(3):
        pages.append([
            (72, 40, "Contrato de Prestacao - Confidencial"),
            (72, 100, f"Clausula propria da pagina {i + 1} com conteudo."),
            (72, 800, f"Pagina {i + 1}"),
        ])
    r = extract("a.pdf", make_pdf(pages))
    texts = [p["text"] for p in r["paragraphs"]]
    assert len(texts) == 3
    assert all("Confidencial" not in t and not t.startswith("Pagina") for t in texts)
    assert r["meta"]["pages"] == 3


def test_pdf_hyphenation_is_joined():
    data = make_pdf([[(72, 100, "A informa-"), (72, 115, "cao completa consta do anexo.")]])
    r = extract("a.pdf", data)
    assert r["paragraphs"][0]["text"] == "A informacao completa consta do anexo."


def test_encrypted_pdf_has_clear_error():
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 100), "Segredo")
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="senha123")
    with pytest.raises(ValueError, match="protegido por senha"):
        extract("a.pdf", data)


def test_pdf_without_text_warns_about_ocr():
    doc = pymupdf.open()
    doc.new_page()
    r = extract("a.pdf", doc.tobytes())
    assert r["paragraphs"] == []
    assert any("OCR" in w for w in r["meta"]["warnings"])
