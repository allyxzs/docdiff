"""Histórico de versões em SQLite (caminho via DOCDIFF_DB)."""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def _db_path():
    return os.environ.get("DOCDIFF_DB") or os.path.join(
        os.path.dirname(__file__), "data", "docdiff.db"
    )


def _conn():
    path = _db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    c = sqlite3.connect(path, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS comparisons (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, document TEXT,
        original TEXT, revised TEXT, summary TEXT, result TEXT)""")
    return c


def save(document, original, revised, result):
    with closing(_conn()) as c, c:
        cur = c.execute(
            "INSERT INTO comparisons (created_at, document, original, revised, summary, result)"
            " VALUES (?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), document, original, revised,
             json.dumps(result["summary"], ensure_ascii=False),
             json.dumps(result, ensure_ascii=False)),
        )
        return cur.lastrowid


def list_all(document=None, limit=100, offset=0):
    sql = ("SELECT id, created_at, document, original, revised, summary"
           " FROM comparisons")
    params = []
    if document:
        sql += " WHERE document = ?"
        params.append(document)
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params += [max(1, min(limit, 500)), max(0, offset)]
    with closing(_conn()) as c:
        rows = c.execute(sql, params).fetchall()
    return [{**dict(r), "summary": json.loads(r["summary"])} for r in rows]


def get(cid):
    with closing(_conn()) as c:
        r = c.execute("SELECT * FROM comparisons WHERE id=?", (cid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["summary"] = json.loads(d["summary"])
    d["result"] = json.loads(d["result"])
    return d


def delete(cid) -> bool:
    with closing(_conn()) as c, c:
        cur = c.execute("DELETE FROM comparisons WHERE id=?", (cid,))
        return cur.rowcount > 0
