import argparse
import json
from pathlib import Path

from .ingest import ingerir


def main() -> None:
    p = argparse.ArgumentParser(prog="pipeline", description="Ingestão Tarifa Social PE (água)")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="Processa planilhas de cadastramento e/ou faturamento")
    pi.add_argument("--cadastramento", type=Path, help="Caminho para o .xls/.xlsx de cadastramento")
    pi.add_argument("--faturamento", type=Path, help="Caminho para o .xls/.xlsx de faturamento")

    sub.add_parser("status", help="Mostra últimas ingestões (placeholder)")

    args = p.parse_args()
    if args.cmd == "ingest":
        if not args.cadastramento and not args.faturamento:
            p.error("Informe ao menos um arquivo (--cadastramento e/ou --faturamento).")
        res = ingerir(args.cadastramento, args.faturamento)
        print(json.dumps(res, indent=2, default=str, ensure_ascii=False))
    elif args.cmd == "status":
        cmd_status()

def cmd_status() -> None:
    from sqlalchemy import text
    from .db import session_scope

    with session_scope() as s:
        rows = s.execute(text("""
            SELECT tipo_fato, fonte_arquivo, linhas_lidas, linhas_carregadas,
                   linhas_rejeitadas, status, finalizado_em
            FROM log_ingestao
            ORDER BY finalizado_em DESC NULLS LAST
            LIMIT 10
        """)).mappings().all()
        if not rows:
            print("(sem registros de ingestão)")
            return
        for r in rows:
            dt = r["finalizado_em"].strftime("%Y-%m-%d %H:%M") if r["finalizado_em"] else "—"
            print(f"[{dt}] {r['tipo_fato']:14s} {r['status']:8s} "
                  f"lidas={r['linhas_lidas']:4d} carregadas={r['linhas_carregadas']:4d} "
                  f"rejeitadas={r['linhas_rejeitadas']:3d}  {r['fonte_arquivo']}")


if __name__ == "__main__":
    main()