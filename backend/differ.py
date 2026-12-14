"""Algoritmos de comparação de texto e tabelas do DocDiff.

Parágrafos podem ser strings ou dicts {"text": ..., "kind": ...}
(kind: "text", "heading" ou "list"), como produzidos pelo extractor.
"""
import difflib
import re

TOKEN = re.compile(r"\s+|\w+(?:[.,]\w+)*|[^\w\s]", re.UNICODE)
PAIR_THRESHOLD = 0.4


def _text(p):
    return p["text"] if isinstance(p, dict) else p


def _kind(p):
    return p.get("kind", "text") if isinstance(p, dict) else "text"


def _words(s):
    return len(s.split())


def word_diff(a: str, b: str) -> list:
    """Diff palavra a palavra; partes vizinhas do mesmo tipo são fundidas."""
    ta, tb = TOKEN.findall(a), TOKEN.findall(b)
    out = []

    def push(kind, text):
        if not text:
            return
        if out and out[-1]["type"] == kind:
            out[-1]["text"] += text
        else:
            out.append({"type": kind, "text": text})

    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            push("equal", "".join(ta[i1:i2]))
        else:
            push("removed", "".join(ta[i1:i2]))
            push("added", "".join(tb[j1:j2]))
    return out


def _ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def diff_paragraphs(a: list, b: list) -> list:
    """Compara sequências de parágrafos.

    Dentro de uma região substituída, cada parágrafo antigo é pareado com o
    novo mais parecido (não apenas com o da mesma posição), para que um
    parágrafo inserido não desloque o pareamento dos demais.
    """
    ta, tb = [_text(p) for p in a], [_text(p) for p in b]
    blocks = []
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            blocks += [{"type": "equal", "text": ta[i], "kind": _kind(a[i])} for i in range(i1, i2)]
        elif op == "delete":
            blocks += [{"type": "removed", "text": ta[i], "kind": _kind(a[i])} for i in range(i1, i2)]
        elif op == "insert":
            blocks += [{"type": "added", "text": tb[j], "kind": _kind(b[j])} for j in range(j1, j2)]
        else:
            old_idx, new_idx = list(range(i1, i2)), list(range(j1, j2))
            pairs = {}
            candidates = sorted(
                ((_ratio(ta[i], tb[j]), i, j) for i in old_idx for j in new_idx),
                reverse=True,
            )
            used_new = set()
            for ratio, i, j in candidates:
                if ratio < PAIR_THRESHOLD:
                    break
                if i in pairs or j in used_new:
                    continue
                pairs[i] = j
                used_new.add(j)
            emitted_new = set()

            def emit_added_before(limit):
                for j in new_idx:
                    if j < limit and j not in used_new and j not in emitted_new:
                        blocks.append({"type": "added", "text": tb[j], "kind": _kind(b[j])})
                        emitted_new.add(j)

            for i in old_idx:
                if i in pairs:
                    j = pairs[i]
                    emit_added_before(j)
                    blocks.append({
                        "type": "modified", "old": ta[i], "new": tb[j],
                        "kind": _kind(b[j]), "parts": word_diff(ta[i], tb[j]),
                    })
                    emitted_new.add(j)
                else:
                    blocks.append({"type": "removed", "text": ta[i], "kind": _kind(a[i])})
            emit_added_before(j2)
    return blocks


def _cell_row(row, cols, status, side):
    cells = []
    for j in range(cols):
        value = row[j] if row is not None and j < len(row) else None
        if status == "equal":
            cells.append({"status": "equal", "old": value, "new": value})
        elif side == "old":
            cells.append({"status": status, "old": value, "new": None})
        else:
            cells.append({"status": status, "old": None, "new": value})
    return cells


def _compare_rows(old, new, cols):
    row, changes = [], 0
    for j in range(cols):
        o = old[j] if j < len(old) else None
        n = new[j] if j < len(new) else None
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
    return row, changes


def diff_table(a: list, b: list) -> dict:
    """Compara tabelas alinhando linhas por conteúdo.

    Inserir uma linha no meio não marca todas as seguintes como alteradas:
    as linhas são alinhadas com SequenceMatcher antes da comparação célula
    a célula.
    """
    cols = max([len(r) for r in a + b] or [0])
    key = lambda r: tuple((c or "").strip().lower() for c in r)  # noqa: E731
    grid, changes = [], 0
    sm = difflib.SequenceMatcher(None, [key(r) for r in a], [key(r) for r in b], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for i in range(i1, i2):
                grid.append(_cell_row(a[i], cols, "equal", "old"))
        elif op == "delete":
            for i in range(i1, i2):
                grid.append(_cell_row(a[i], cols, "removed", "old"))
                changes += sum(1 for c in grid[-1] if c["old"] is not None)
        elif op == "insert":
            for j in range(j1, j2):
                grid.append(_cell_row(b[j], cols, "added", "new"))
                changes += sum(1 for c in grid[-1] if c["new"] is not None)
        else:
            old_rows, new_rows = a[i1:i2], b[j1:j2]
            pairs = {}
            candidates = sorted(
                ((_ratio(" | ".join(key(r1)), " | ".join(key(r2))), x, y)
                 for x, r1 in enumerate(old_rows) for y, r2 in enumerate(new_rows)),
                reverse=True,
            )
            used = set()
            for ratio, x, y in candidates:
                if ratio < PAIR_THRESHOLD:
                    break
                if x in pairs or y in used:
                    continue
                pairs[x] = y
                used.add(y)
            emitted = set()
            for x, old in enumerate(old_rows):
                if x in pairs:
                    y = pairs[x]
                    for yy in range(y):
                        if yy not in used and yy not in emitted:
                            grid.append(_cell_row(new_rows[yy], cols, "added", "new"))
                            changes += sum(1 for c in grid[-1] if c["new"] is not None)
                            emitted.add(yy)
                    row, n = _compare_rows(old, new_rows[y], cols)
                    grid.append(row)
                    changes += n
                    emitted.add(y)
                else:
                    grid.append(_cell_row(old, cols, "removed", "old"))
                    changes += sum(1 for c in grid[-1] if c["old"] is not None)
            for y, new in enumerate(new_rows):
                if y not in emitted:
                    grid.append(_cell_row(new, cols, "added", "new"))
                    changes += sum(1 for c in grid[-1] if c["new"] is not None)
    return {"rows": grid, "changes": changes}


def _table_similarity(a: list, b: list) -> float:
    flat = lambda t: [ (c or "").strip().lower() for row in t for c in row if (c or "").strip()]  # noqa: E731
    fa, fb = flat(a), flat(b)
    if not fa or not fb:
        return 0.0
    return difflib.SequenceMatcher(None, fa, fb, autojunk=False).ratio()


def diff_tables(a: list, b: list) -> list:
    """Pareia tabelas por semelhança de conteúdo, não só pela posição.

    Inserir uma tabela no início não desloca a comparação das demais.
    Tabelas sem par aparecem como adicionadas/removidas.
    """
    pairs = {}
    candidates = sorted(
        ((_table_similarity(ta, tb), i, j) for i, ta in enumerate(a) for j, tb in enumerate(b)),
        reverse=True,
    )
    used_old = set()
    for ratio, i, j in candidates:
        if ratio < 0.3:
            break
        if j in pairs or i in used_old:
            continue
        pairs[j] = i
        used_old.add(i)

    out = []
    for j, tb in enumerate(b):
        if j in pairs:
            i = pairs[j]
            d = diff_table(a[i], tb)
            d.update(status="compared", original_index=i + 1, revised_index=j + 1)
        else:
            d = diff_table([], tb)
            d.update(status="added", original_index=None, revised_index=j + 1)
        out.append(d)
    for i, ta in enumerate(a):
        if i not in used_old:
            d = diff_table(ta, [])
            d.update(status="removed", original_index=i + 1, revised_index=None)
            out.append(d)
    for k, d in enumerate(out):
        d["index"] = k + 1
    return out


def compare(doc_a: dict, doc_b: dict) -> dict:
    blocks = diff_paragraphs(doc_a["paragraphs"], doc_b["paragraphs"])
    tables = diff_tables(doc_a["tables"], doc_b["tables"])

    words_added = words_removed = equal_words = 0
    for bl in blocks:
        if bl["type"] == "added":
            words_added += _words(bl["text"])
        elif bl["type"] == "removed":
            words_removed += _words(bl["text"])
        elif bl["type"] == "equal":
            equal_words += _words(bl["text"])
        elif bl["type"] == "modified":
            for p in bl["parts"]:
                if p["type"] == "added":
                    words_added += _words(p["text"])
                elif p["type"] == "removed":
                    words_removed += _words(p["text"])
                else:
                    equal_words += _words(p["text"])

    # Palavras das células também contam: uma tabela nova não pode
    # resultar em "100% semelhante" só porque o texto não mudou.
    for t in tables:
        for row in t["rows"]:
            for c in row:
                if c["status"] == "equal":
                    equal_words += _words(c["new"] or "")
                elif c["status"] == "added":
                    words_added += _words(c["new"] or "")
                elif c["status"] == "removed":
                    words_removed += _words(c["old"] or "")
                else:
                    for p in word_diff(c["old"] or "", c["new"] or ""):
                        if p["type"] == "added":
                            words_added += _words(p["text"])
                        elif p["type"] == "removed":
                            words_removed += _words(p["text"])
                        else:
                            equal_words += _words(p["text"])

    cell_words = lambda doc: sum(_words(c or "") for t in doc["tables"] for r in t for c in r)  # noqa: E731
    total_a = sum(_words(_text(p)) for p in doc_a["paragraphs"]) + cell_words(doc_a)
    total_b = sum(_words(_text(p)) for p in doc_b["paragraphs"]) + cell_words(doc_b)
    denom = max(total_a, total_b)
    similarity = 100.0 if denom == 0 else round(100 * equal_words / denom, 1)

    summary = {
        "added": sum(1 for b in blocks if b["type"] == "added"),
        "removed": sum(1 for b in blocks if b["type"] == "removed"),
        "modified": sum(1 for b in blocks if b["type"] == "modified"),
        "unchanged": sum(1 for b in blocks if b["type"] == "equal"),
        "words_added": words_added,
        "words_removed": words_removed,
        "words_original": total_a,
        "words_revised": total_b,
        "table_changes": sum(t["changes"] for t in tables),
        "tables_added": sum(1 for t in tables if t["status"] == "added"),
        "tables_removed": sum(1 for t in tables if t["status"] == "removed"),
        "tables_compared": sum(1 for t in tables if t["status"] == "compared"),
        "similarity": similarity,
    }
    warnings = []
    for side, doc in (("original", doc_a), ("revisado", doc_b)):
        for w in (doc.get("meta") or {}).get("warnings", []):
            warnings.append(f"Documento {side}: {w}")
    return {
        "blocks": blocks,
        "tables": tables,
        "summary": summary,
        "meta": {"original": doc_a.get("meta"), "revised": doc_b.get("meta")},
        "warnings": warnings,
    }
