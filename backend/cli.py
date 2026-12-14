"""CLI do DocDiff: compara dois arquivos sem subir o servidor.

Uso: python cli.py original.pdf revisado.docx [--html relatorio.html] [--json saida.json]
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

from differ import compare
from extractor import extract
from report import build_html

VERSION = "1.1.0"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="docdiff", description="Compara duas versões de um documento (PDF ou DOCX).")
    parser.add_argument("original")
    parser.add_argument("revised")
    parser.add_argument("--document", default="", help="nome do documento no relatório")
    parser.add_argument("--html", metavar="ARQUIVO", help="grava o relatório HTML neste arquivo")
    parser.add_argument("--json", metavar="ARQUIVO", help="grava o resultado completo em JSON")
    parser.add_argument("--version", action="version", version=f"docdiff {VERSION}")
    args = parser.parse_args(argv)

    docs = []
    for path in (args.original, args.revised):
        try:
            with open(path, "rb") as fh:
                docs.append(extract(os.path.basename(path), fh.read()))
        except OSError as e:
            print(f"erro: não foi possível ler {path}: {e.strerror}", file=sys.stderr)
            return 2
        except ValueError as e:
            print(f"erro: {path}: {e}", file=sys.stderr)
            return 2

    result = compare(*docs)
    s = result["summary"]
    print(f"DocDiff — {os.path.basename(args.original)} → {os.path.basename(args.revised)}")
    for w in result["warnings"]:
        print(f"aviso: {w}")
    print(f"Similaridade: {s['similarity']}%  "
          f"(palavras {s['words_original']} → {s['words_revised']}, "
          f"+{s['words_added']} / −{s['words_removed']})")
    print(f"Parágrafos: +{s['added']} adicionados, −{s['removed']} removidos, "
          f"~{s['modified']} modificados, {s['unchanged']} sem alteração")
    print(f"Tabelas: {s['tables_compared']} comparadas, +{s['tables_added']} novas, "
          f"−{s['tables_removed']} removidas, {s['table_changes']} célula(s) alterada(s)")

    record = {
        "id": 0, "document": args.document or os.path.basename(args.original),
        "original": os.path.basename(args.original),
        "revised": os.path.basename(args.revised),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "summary": s, "result": result,
    }
    if args.html:
        with open(args.html, "w", encoding="utf-8") as fh:
            fh.write(build_html(record))
        print(f"Relatório HTML gravado em {args.html}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(record, fh, ensure_ascii=False, indent=2)
        print(f"JSON gravado em {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
