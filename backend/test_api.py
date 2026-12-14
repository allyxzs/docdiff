import io
import os

import docx
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCDIFF_DB", str(tmp_path / "test.db"))
    import app
    return TestClient(app.app)


def docx_bytes(text):
    d = docx.Document()
    d.add_paragraph(text)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def upload(client, a="O prazo é de 30 dias.", b="O prazo é de 60 dias.", document="Contrato"):
    return client.post("/api/compare", data={"document": document}, files={
        "original": ("v1.docx", docx_bytes(a),
                     "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        "revised": ("v2.docx", docx_bytes(b),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    })


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True, "version": "1.1.0"}


def test_compare_history_and_reports(client):
    r = upload(client)
    assert r.status_code == 200
    rec = r.json()
    assert rec["document"] == "Contrato"
    assert rec["summary"]["modified"] == 1
    assert rec["result"]["meta"]["original"]["format"] == "docx"

    history = client.get("/api/history").json()
    assert [h["id"] for h in history] == [rec["id"]]
    assert client.get("/api/history", params={"document": "Outro"}).json() == []
    assert client.get(f"/api/history/{rec['id']}").status_code == 200

    html = client.get(f"/api/report/{rec['id']}.html")
    assert html.status_code == 200
    assert "Relatório de alterações" in html.text
    assert client.get(f"/api/report/{rec['id']}.json").json()["id"] == rec["id"]


def test_delete_missing_is_404(client):
    assert client.delete("/api/history/999").status_code == 404
    rec = upload(client).json()
    assert client.delete(f"/api/history/{rec['id']}").status_code == 200
    assert client.get(f"/api/history/{rec['id']}").status_code == 404


def test_empty_and_unsupported_files(client):
    r = client.post("/api/compare", files={
        "original": ("v1.docx", b"", "application/octet-stream"),
        "revised": ("v2.docx", docx_bytes("Oi."), "application/octet-stream"),
    })
    assert r.status_code == 400
    r = client.post("/api/compare", files={
        "original": ("v1.txt", b"texto", "text/plain"),
        "revised": ("v2.docx", docx_bytes("Oi."), "application/octet-stream"),
    })
    assert r.status_code == 400
    assert "Formato não suportado" in r.json()["detail"]


def test_oversized_upload_is_413(client, monkeypatch):
    import app
    monkeypatch.setattr(app, "MAX", 1024)
    big = docx_bytes("palavra " * 500)
    assert len(big) > 1024
    r = client.post("/api/compare", files={
        "original": ("v1.docx", big, "application/octet-stream"),
        "revised": ("v2.docx", docx_bytes("Oi."), "application/octet-stream"),
    })
    assert r.status_code == 413


def test_cors_is_not_wildcard(client):
    r = client.get("/api/history", headers={"Origin": "https://evil.example"})
    assert r.headers.get("access-control-allow-origin") != "*"
    r = client.get("/api/history", headers={"Origin": "http://localhost:5173"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_history_limit_validation(client):
    assert client.get("/api/history", params={"limit": 0}).status_code == 422
    assert client.get("/api/history", params={"limit": 5}).status_code == 200
