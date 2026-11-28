"""Geração do relatório HTML das alterações."""
from html import escape


def _parts(parts):
    out = []
    for p in parts:
        t = escape(p["text"])
        out.append(f"<ins>{t}</ins>" if p["type"] == "added" else f"<del>{t}</del>" if p["type"] == "removed" else t)
    return "".join(out)


def build_html(rec):
    r, s = rec["result"], rec["summary"]
    rows = []
    for b in r["blocks"]:
        if b["type"] == "added":
            rows.append(f'<p class="add">+ {escape(b["text"])}</p>')
        elif b["type"] == "removed":
            rows.append(f'<p class="rem">− {escape(b["text"])}</p>')
        elif b["type"] == "modified":
            rows.append(f'<p class="mod">~ {_parts(b["parts"])}</p>')
    tables = []
    for t in r["tables"]:
        if not t["changes"]:
            continue
        trs = "".join("<tr>" + "".join(
            f'<td class="{c["status"]}">' + (escape(c["new"] or "") if c["status"] == "equal" else
            f'<del>{escape(c["old"] or "")}</del> <ins>{escape(c["new"] or "")}</ins>') + "</td>" for c in row) + "</tr>" for row in t["rows"])
        tables.append(f'<h3>Tabela {t["index"]} — {t["changes"]} célula(s) alterada(s)</h3><table>{trs}</table>')
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Relatório DocDiff #{rec['id']}</title>
<style>body{{font-family:Georgia,serif;max-width:860px;margin:40px auto;color:#1c1c1c;padding:0 16px}}
ins{{background:#d8f5dc;text-decoration:none}}del{{background:#fbdada}}.add{{border-left:4px solid #2f9e44;padding-left:8px}}
.rem{{border-left:4px solid #e03131;padding-left:8px}}.mod{{border-left:4px solid #f08c00;padding-left:8px}}
table{{border-collapse:collapse;width:100%}}td{{border:1px solid #ccc;padding:4px 6px}}td.modified{{background:#fff4e0}}
td.added{{background:#e6f8e9}}td.removed{{background:#fde8e8}}.k{{display:flex;gap:24px;flex-wrap:wrap}}</style></head><body>
<h1>Relatório de alterações</h1><p><b>{escape(rec['document'])}</b> — {escape(rec['original'])} → {escape(rec['revised'])}<br>{rec['created_at']}</p>
<div class="k"><span>Adicionados: {s['added']}</span><span>Removidos: {s['removed']}</span><span>Modificados: {s['modified']}</span>
<span>Palavras +{s['words_added']} / −{s['words_removed']}</span><span>Células alteradas: {s['table_changes']}</span><span>Similaridade: {s['similarity']}%</span></div>
<h2>Texto</h2>{''.join(rows) or '<p>Nenhuma alteração de texto.</p>'}<h2>Tabelas</h2>{''.join(tables) or '<p>Nenhuma alteração em tabelas.</p>'}</body></html>"""
