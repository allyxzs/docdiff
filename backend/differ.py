"""Algoritmos de comparação de texto e tabelas."""
import difflib
import re

TOKEN = re.compile(r"\s+|\w+|[^\w\s]", re.UNICODE)


def word_diff(a: str, b: str) -> list:
    ta, tb = TOKEN.findall(a), TOKEN.findall(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            out.append({"type": "equal", "text": "".join(ta[i1:i2])})
        else:
            if i2 > i1:
                out.append({"type": "removed", "text": "".join(ta[i1:i2])})
            if j2 > j1:
                out.append({"type": "added", "text": "".join(tb[j1:j2])})
    return out


def diff_paragraphs(a: list, b: list) -> list:
    blocks = []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            blocks += [{"type": "equal", "text": t} for t in a[i1:i2]]
        elif op == "delete":
            blocks += [{"type": "removed", "text": t} for t in a[i1:i2]]
        elif op == "insert":
            blocks += [{"type": "added", "text": t} for t in b[j1:j2]]
        else:
            old, new = a[i1:i2], b[j1:j2]
            for k in range(max(len(old), len(new))):
                o = old[k] if k < len(old) else None
                n = new[k] if k < len(new) else None
                if o is not None and n is not None and difflib.SequenceMatcher(None, o, n).ratio() > 0.4:
                    blocks.append({"type": "modified", "old": o, "new": n, "parts": word_diff(o, n)})
                else:
                    if o is not None:
                        blocks.append({"type": "removed", "text": o})
                    if n is not None:
                        blocks.append({"type": "added", "text": n})
    return blocks


def diff_table(a: list, b: list) -> dict:
    rows = max(len(a), len(b))
    cols = max([len(r) for r in a + b] or [0])
    grid, changes = [], 0
    for i in range(rows):
        row = []
        for j in range(cols):
            o = a[i][j] if i < len(a) and j < len(a[i]) else None
            n = b[i][j] if i < len(b) and j < len(b[i]) else None
            if o == n:
                st = "equal"
            elif o is None:
                st = "added"
            elif n is None:
                st = "removed"
            else:
                st = "modified"
            if st != "equal":
                changes += 1
            row.append({"status": st, "old": o, "new": n})
        grid.append(row)
    return {"rows": grid, "changes": changes}


def diff_tables(a: list, b: list) -> list:
    out = []
    for k in range(max(len(a), len(b))):
        ta = a[k] if k < len(a) else []
        tb = b[k] if k < len(b) else []
        status = "added" if not ta else "removed" if not tb else "compared"
        d = diff_table(ta, tb)
        d.update(index=k + 1, status=status)
        out.append(d)
    return out


def compare(doc_a: dict, doc_b: dict) -> dict:
    blocks = diff_paragraphs(doc_a["paragraphs"], doc_b["paragraphs"])
    tables = diff_tables(doc_a["tables"], doc_b["tables"])
    words_added = words_removed = 0
    for bl in blocks:
        if bl["type"] == "added":
            words_added += len(bl["text"].split())
        elif bl["type"] == "removed":
            words_removed += len(bl["text"].split())
        elif bl["type"] == "modified":
            for p in bl["parts"]:
                if p["type"] == "added":
                    words_added += len(p["text"].split())
                elif p["type"] == "removed":
                    words_removed += len(p["text"].split())
    total = len(blocks) or 1
    equal = sum(1 for b in blocks if b["type"] == "equal")
    summary = {
        "added": sum(1 for b in blocks if b["type"] == "added"),
        "removed": sum(1 for b in blocks if b["type"] == "removed"),
        "modified": sum(1 for b in blocks if b["type"] == "modified"),
        "words_added": words_added,
        "words_removed": words_removed,
        "table_changes": sum(t["changes"] for t in tables),
        "similarity": round(100 * equal / total, 1),
    }
    return {"blocks": blocks, "tables": tables, "summary": summary}
