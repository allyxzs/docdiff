import io
import json

import docx

import cli
import storage
from differ import compare
from report import build_html


def sample_result():
    return compare(
        {"paragraphs": ["<script>alert(1)</script> prazo 30"], "tables": [[["A", "1"]]]},
        {"paragraphs": ["<script>alert(1)</script> prazo 60"], "tables": [[["A", "2"]]]},
    )


def test_storage_roundtrip_filter_and_delete(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCDIFF_DB", str(tmp_path / "db.sqlite"))
    cid = storage.save("Contrato", "v1.docx", "v2.docx", sample_result())
    assert storage.get(cid)["document"] == "Contrato"
    assert len(storage.list_all()) == 1
    assert storage.list_all(document="Outro") == []
    assert storage.list_all(limit=0)  # limite é limitado inferiormente
    assert storage.delete(cid) is True
    assert storage.delete(cid) is False
    assert storage.get(cid) is None


def test_report_escapes_html_and_formats_date():
    rec = {
        "id": 7, "document": "Contrato <b>x</b>", "original": "v1.docx",
        "revised": "v2.docx", "created_at": "2026-12-14T20:00:00+00:00",
        "summary": sample_result()["summary"], "result": sample_result(),
    }
    html = build_html(rec)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert "14/12/2026 às 20:00 (UTC)" in html
    assert "Similaridade" in html or "similaridade" in html


def _write_docx(path, text):
    d = docx.Document()
    d.add_paragraph(text)
    d.save(path)


def test_cli_compare_and_outputs(tmp_path, capsys):
    a, b = tmp_path / "v1.docx", tmp_path / "v2.docx"
    _write_docx(a, "O prazo é de 30 dias.")
    _write_docx(b, "O prazo é de 60 dias.")
    html, js = tmp_path / "r.html", tmp_path / "r.json"
    code = cli.main([str(a), str(b), "--html", str(html), "--json", str(js)])
    assert code == 0
    out = capsys.readouterr().out
    assert "Similaridade:" in out
    assert "Relatório de alterações" in html.read_text(encoding="utf-8")
    assert json.loads(js.read_text(encoding="utf-8"))["summary"]["modified"] == 1


def test_cli_missing_file(tmp_path, capsys):
    assert cli.main([str(tmp_path / "nada.pdf"), str(tmp_path / "nada2.pdf")]) == 2
    assert "erro" in capsys.readouterr().err
