"""CLI: python -m controlling_reporting run deník.csv --opening-cash 6000000"""
from __future__ import annotations

import argparse
import sys
from decimal import Decimal
from pathlib import Path

from .accounts import CASH_PREFIXES, DIRECT_COST_PREFIXES, REVENUE_ACCOUNT_PREFIXES
from .report import build_report, write_workbook


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="controlling_reporting",
        description="Z účetního deníku vygeneruje předvahu, výkaz CF, pohled per hra/klient a kontroly konzistence.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Vygeneruj reportingový balíček z deníku.")
    run_p.add_argument("journal", type=Path, help="Cesta k CSV deníku (cislo,datum,doklad,popis,md,dal,castka,stredisko,zakazka,poznamka,klient).")
    run_p.add_argument("--opening-cash", type=str, default="0", help="Počáteční stav peněžních účtů (Kč) na začátku období.")
    run_p.add_argument("--chart", type=Path, default=None, help="Vlastní účtová osnova (CSV: ucet,nazev,poznamka). Výchozí = referenční osnova projektu.")
    run_p.add_argument("--output", type=Path, default=Path("reporting_balicek.xlsx"), help="Cesta k výstupnímu .xlsx souboru.")
    run_p.add_argument("--cash-accounts", type=str, default=",".join(CASH_PREFIXES),
                        help="Čárkou oddělené prefixy peněžních účtů (banka, pokladna…). Výchozí: " + ",".join(CASH_PREFIXES))
    run_p.add_argument("--zakazka-required-accounts", type=str, default=",".join(DIRECT_COST_PREFIXES + REVENUE_ACCOUNT_PREFIXES),
                        help="Čárkou oddělené prefixy účtů, které musí vždy nést kód zakázky. Prázdný řetězec = kontrolu vypnout (jiná účtová osnova).")
    run_p.add_argument("--no-klient-check", action="store_true",
                        help="Vypni kontrolu 'každá tržba má klienta' (např. retailové hotovostní tržby bez ID zákazníka).")

    args = parser.parse_args(argv)

    if args.command == "run":
        cash_prefixes = tuple(p for p in args.cash_accounts.split(",") if p)
        zakazka_prefixes = tuple(p for p in args.zakazka_required_accounts.split(",") if p) or None
        bundle = build_report(
            args.journal,
            Decimal(args.opening_cash),
            args.chart,
            cash_prefixes=cash_prefixes,
            zakazka_required_prefixes=zakazka_prefixes,
            require_klient_on_revenue=not args.no_klient_check,
        )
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
