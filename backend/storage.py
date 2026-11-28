"""Histórico de versões em SQLite."""
import json
import os
import sqlite3
from datetime import datetime, timezone

DB = os.path.join(os.path.dirname(__file__), "data", "docdiff.db")


def _conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS comparisons (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, document TEXT,
        original TEXT, revised TEXT, summary TEXT, result TEXT)""")
    return c


def save(document, original, revised, result):
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO comparisons (created_at, document, original, revised, summary, result) VALUES (?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), document, original, revised,
             json.dumps(result["summary"]), json.dumps(result)))
        return cur.lastrowid


def list_all():
    with _conn() as c:
        rows = c.execute("SELECT id, created_at, document, original, revised, summary FROM comparisons ORDER BY id DESC").fetchall()
    return [{**dict(r), "summary": json.loads(r["summary"])} for r in rows]


def get(cid):
    with _conn() as c:
        r = c.execute("SELECT * FROM comparisons WHERE id=?", (cid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["summary"] = json.loads(d["summary"])
    d["result"] = json.loads(d["result"])
    return d


def delete(cid):
    with _conn() as c:
        c.execute("DELETE FROM comparisons WHERE id=?", (cid,))
