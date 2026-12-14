"""API do DocDiff (FastAPI)."""
import os

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import storage
from differ import compare
from extractor import extract
from report import build_html

VERSION = "1.1.0"
MAX = 25 * 1024 * 1024
CHUNK = 1024 * 1024

app = FastAPI(title="DocDiff API", version=VERSION)

_origins = [
    o.strip() for o in os.environ.get(
        "DOCDIFF_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173",
    ).split(",") if o.strip()
]
app.add_middleware(
    CORSMiddleware, allow_origins=_origins,
    allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"],
)


async def _read_limited(upload: UploadFile) -> bytes:
    """Lê o upload em partes e corta assim que passa do limite.

    Ler o arquivo inteiro antes de conferir o tamanho permitiria derrubar
    o servidor com um upload gigante.
    """
    parts, total = [], 0
    while True:
        chunk = await upload.read(CHUNK)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX:
            raise HTTPException(413, "Arquivo maior que 25 MB.")
        parts.append(chunk)
    return b"".join(parts)


@app.get("/api/health")
def health():
    return {"ok": True, "version": VERSION}


@app.post("/api/compare")
async def compare_docs(
    original: UploadFile = File(...),
    revised: UploadFile = File(...),
    document: str = Form(""),
):
    files, names = [], []
    for f in (original, revised):
        data = await _read_limited(f)
        if not data:
            raise HTTPException(400, f"O arquivo {f.filename or 'enviado'} está vazio.")
        try:
            files.append(extract(f.filename or "", data))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except Exception:
            raise HTTPException(422, f"Não foi possível ler {f.filename or 'o arquivo'}.")
        names.append(f.filename or "documento")
    result = compare(*files)
    name = document.strip()[:200] or names[0]
    cid = storage.save(name, names[0], names[1], result)
    return storage.get(cid)


@app.get("/api/history")
def history(
    document: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return storage.list_all(document=document, limit=limit, offset=offset)


@app.get("/api/history/{cid}")
def detail(cid: int):
    rec = storage.get(cid)
    if not rec:
        raise HTTPException(404, "Comparação não encontrada.")
    return rec


@app.delete("/api/history/{cid}")
def remove(cid: int):
    if not storage.delete(cid):
        raise HTTPException(404, "Comparação não encontrada.")
    return {"ok": True}


@app.get("/api/report/{cid}.html", response_class=HTMLResponse)
def report_html(cid: int):
    return HTMLResponse(
        build_html(detail(cid)),
        headers={"Content-Disposition": f'attachment; filename="docdiff-{cid}.html"'},
    )


@app.get("/api/report/{cid}.json")
def report_json(cid: int):
    return JSONResponse(
        detail(cid),
        headers={"Content-Disposition": f'attachment; filename="docdiff-{cid}.json"'},
    )


# Em produção (Docker), o mesmo processo serve o frontend compilado.
_dist = os.environ.get(
    "DOCDIFF_FRONTEND_DIST",
    os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"),
)
if os.path.isdir(_dist):
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
