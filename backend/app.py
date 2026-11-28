"""API do DocDiff."""
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

import storage
from differ import compare
from extractor import extract
from report import build_html

MAX = 25 * 1024 * 1024
app = FastAPI(title="DocDiff API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.post("/api/compare")
async def compare_docs(original: UploadFile = File(...), revised: UploadFile = File(...), document: str = Form("")):
    files = []
    for f in (original, revised):
        data = await f.read()
        if len(data) > MAX:
            raise HTTPException(413, "Arquivo maior que 25 MB.")
        try:
            files.append(extract(f.filename, data))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except Exception:
            raise HTTPException(422, f"Não foi possível ler {f.filename}.")
    result = compare(*files)
    name = document.strip() or original.filename
    cid = storage.save(name, original.filename, revised.filename, result)
    return storage.get(cid)


@app.get("/api/history")
def history(document: str | None = None):
    items = storage.list_all()
    return [i for i in items if not document or i["document"] == document]


@app.get("/api/history/{cid}")
def detail(cid: int):
    rec = storage.get(cid)
    if not rec:
        raise HTTPException(404, "Comparação não encontrada.")
    return rec


@app.delete("/api/history/{cid}")
def remove(cid: int):
    storage.delete(cid)
    return {"ok": True}


@app.get("/api/report/{cid}.html", response_class=HTMLResponse)
def report_html(cid: int):
    rec = detail(cid)
    return HTMLResponse(build_html(rec), headers={"Content-Disposition": f'attachment; filename="docdiff-{cid}.html"'})


@app.get("/api/report/{cid}.json")
def report_json(cid: int):
    return JSONResponse(detail(cid), headers={"Content-Disposition": f'attachment; filename="docdiff-{cid}.json"'})
