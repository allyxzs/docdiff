"""Geração do relatório HTML autossuficiente das alterações."""
from datetime import datetime
from html import escape

_STATUS_LABEL = {"added": "nova", "removed": "removida", "compared": "comparada"}


def _parts(parts):
    out = []
    for p in parts:
        t = escape(p["text"])
        if p["type"] == "added":
            out.append(f"<ins>{t}</ins>")
        elif p["type"] == "removed":
            out.append(f"<del>{t}</del>")
        else:
            out.append(t)
    return "".join(out)


def _cell(c):
    old, new = escape(c["old"] or ""), escape(c["new"] or "")
    if c["status"] == "equal":
        body = new
    elif c["status"] == "added":
        body = f"<ins>{new}</ins>" if new else ""
    elif c["status"] == "removed":
        body = f"<del>{old}</del>" if old else ""
    else:
        body = f"<del>{old}</del> <ins>{new}</ins>"
    return f'<td class="{c["status"]}">{body}</td>'


def _date(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y às %H:%M (UTC)")
    except (TypeError, ValueError):
        return escape(str(iso or ""))


def build_html(rec):
    r, s = rec["result"], rec["summary"]
    rows, unchanged = [], 0
    for b in r["blocks"]:
        cls = "blk " + b["type"] + (" heading" if b.get("kind") == "heading" else "")
        if b["type"] == "added":
            rows.append(f'<p class="{cls}"><span class="mark">+</span><ins>{escape(b["text"])}</ins></p>')
        elif b["type"] == "removed":
            rows.append(f'<p class="{cls}"><span class="mark">−</span><del>{escape(b["text"])}</del></p>')
        elif b["type"] == "modified":
            rows.append(f'<p class="{cls}"><span class="mark">~</span>{_parts(b["parts"])}</p>')
        else:
            unchanged += 1

    tables = []
    for t in r["tables"]:
        if not t["changes"]:
            continue
        trs = "".join("<tr>" + "".join(_cell(c) for c in row) + "</tr>" for row in t["rows"])
        label = _STATUS_LABEL.get(t["status"], t["status"])
        tables.append(
            f'<h3>Tabela {t["index"]} ({label}) — {t["changes"]} célula(s) alterada(s)</h3>'
            f"<table>{trs}</table>"
        )

    warnings = "".join(
        f'<p class="warn">⚠ {escape(w)}</p>' for w in r.get("warnings", [])
    )
    meta = r.get("meta") or {}
    meta_bits = []
    for side, label in (("original", "Original"), ("revised", "Revisado")):
        m = meta.get(side)
        if m:
            pages = f', {m["pages"]} página(s)' if m.get("pages") else ""
            meta_bits.append(
                f'{label}: {escape(str(m.get("format", "")).upper())}{pages}, '
                f'{m.get("paragraphs", 0)} parágrafo(s), {m.get("tables", 0)} tabela(s), '
                f'{m.get("words", 0)} palavra(s)'
            )
    meta_html = "".join(f"<li>{escape(b)}</li>" for b in meta_bits)
    similarity = s.get("similarity", 0)

    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório DocDiff #{rec['id']} — {escape(rec['document'])}</title>
<style>
body{{font-family:Georgia,'Times New Roman',serif;max-width:860px;margin:40px auto;color:#211d18;background:#fdfaf3;padding:0 18px 48px;line-height:1.6}}
h1{{font-size:30px;margin:0 0 4px}} h2{{border-bottom:2px solid #211d18;padding-bottom:4px;margin-top:34px}}
.sub{{color:#6f675c}} ins{{background:#dcf2e2;color:#14532d;text-decoration:none;border-radius:2px;padding:0 1px}}
del{{background:#fbe1de;color:#8c1d18;border-radius:2px;padding:0 1px}}
.blk{{position:relative;padding-left:26px;margin:0 0 10px}} .mark{{position:absolute;left:4px;font-family:ui-monospace,monospace;font-weight:700}}
.blk.added{{border-left:3px solid #1f7a44}} .blk.added .mark{{color:#1f7a44}}
.blk.removed{{border-left:3px solid #b3261e}} .blk.removed .mark{{color:#b3261e}}
.blk.modified{{border-left:3px solid #b86e00}} .blk.modified .mark{{color:#b86e00}}
.blk.heading{{font-weight:700;font-size:1.12em}}
.k{{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}} .k span{{border:1px solid #ddd2bd;background:#fffdf7;border-radius:6px;padding:8px 12px}}
.k b{{display:block;font-size:20px}} .k small{{color:#6f675c}}
.bar{{height:10px;background:#eee3cb;border-radius:99px;overflow:hidden}} .bar i{{display:block;height:100%;background:#23395b}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin-bottom:18px}} td{{border:1px solid #d8cdb6;padding:5px 7px;vertical-align:top}}
td.modified{{background:#fdf0d9}} td.added{{background:#e9f7ec}} td.removed{{background:#fdeceb}}
.warn{{background:#fdf0d9;border-left:4px solid #b86e00;padding:8px 12px}} ul.meta{{color:#6f675c;font-size:14px}}
@media print{{body{{background:#fff;margin:0}}}}
</style></head><body>
<h1>Relatório de alterações</h1>
<p class="sub"><b>{escape(rec['document'])}</b> — {escape(rec['original'])} → {escape(rec['revised'])}<br>{_date(rec['created_at'])}</p>
{warnings}
<div class="k">
<span><b>{s['added']}</b><small>parágrafos adicionados</small></span>
<span><b>{s['removed']}</b><small>removidos</small></span>
<span><b>{s['modified']}</b><small>modificados</small></span>
<span><b>+{s['words_added']} / −{s['words_removed']}</b><small>palavras</small></span>
<span><b>{s['table_changes']}</b><small>células alteradas</small></span>
<span><b>{similarity}%</b><small>similaridade</small></span>
</div>
<div class="bar" role="img" aria-label="Similaridade de {similarity}%"><i style="width:{similarity}%"></i></div>
{f'<ul class="meta">{meta_html}</ul>' if meta_html else ''}
<h2>Texto</h2>
{''.join(rows) or '<p>Nenhuma alteração de texto.</p>'}
{f'<p class="sub">{unchanged} parágrafo(s) sem alteração foram omitidos.</p>' if unchanged else ''}
<h2>Tabelas</h2>
{''.join(tables) or '<p>Nenhuma alteração em tabelas.</p>'}
<p class="sub">Gerado pelo DocDiff. A similaridade conta palavras iguais (texto e células) sobre o maior dos dois documentos.</p>
</body></html>"""
