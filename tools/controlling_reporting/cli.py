"""CLI: python -m controlling_reporting run deník.csv --opening-cash 6000000"""
from __future__ import annotations

import argparse
import sys
from decimal import Decimal
from pathlib import Path

from .report import build_report, write_workbook


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="controlling_reporting",
        description="Z účetního deníku vygeneruje předvahu, výkaz CF, pohled per hra/klient a kontroly konzistence.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Vygeneruj reportingový balíček z deníku.")
    run_p.add_argument("journal", type=Path, help="Cesta k CSV deníku (cislo,datum,doklad,popis,md,dal,castka,stredisko,zakazka,poznamka,klient).")
    run_p.add_argument("--opening-cash", type=str, default="0", help="Počáteční stav bankovního účtu (Kč) na začátku období.")
    run_p.add_argument("--chart", type=Path, default=None, help="Vlastní účtová osnova (CSV: ucet,nazev,poznamka). Výchozí = referenční osnova projektu.")
    run_p.add_argument("--output", type=Path, default=Path("reporting_balicek.xlsx"), help="Cesta k výstupnímu .xlsx souboru.")

    args = parser.parse_args(argv)

    if args.command == "run":
        bundle = build_report(args.journal, Decimal(args.opening_cash), args.chart)
        write_workbook(bundle, args.output)

        tb = bundle.trial_balance
        cf = bundle.cash_flow
        print(f"Předvaha: obrat MD = obrat DAL = {tb.md_total:,.0f} Kč (rozdíl {tb.md_dal_diff})")
        print(f"Výsledek hospodaření: {tb.vysledek:,.0f} Kč")
        print(f"Čistý peněžní tok: {cf.cista_zmena_penez:,.0f} Kč "
              f"(z {cf.opening_cash:,.0f} na {cf.konecny_stav_penez:,.0f} Kč)")
        print()
        for i, chk in enumerate(bundle.checks, start=1):
            status = "✓ OK" if chk.ok else "✗ CHYBA"
            print(f"  [{status}] {i}. {chk.nazev} — {chk.detail}")
        print()
        stav = "✓ VŠE KONZISTENTNÍ" if bundle.vsechny_kontroly_ok else "✗ ZKONTROLUJTE CHYBY"
        print(f"CELKOVÝ STAV: {stav}")
        print(f"\nReportingový balíček uložen do: {args.output}")
        return 0 if bundle.vsechny_kontroly_ok else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
