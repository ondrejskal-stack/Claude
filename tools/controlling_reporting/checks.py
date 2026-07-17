"""Kontroly konzistence — živé vazby a validace dle pravidel Metodiky a Účtové osnovy."""
from __future__ import annotations

from dataclasses import dataclass

from .accounts import ChartOfAccounts, DIRECT_COST_PREFIXES, REVENUE_ACCOUNT_PREFIXES
from .cashflow import CashFlowStatement
from .game_view import NON_GAME_ZAKAZKA
from .journal import Journal
from .trial_balance import TrialBalance


@dataclass(frozen=True)
class CheckResult:
    nazev: str
    ok: bool
    detail: str


def run_checks(
    journal: Journal, chart: ChartOfAccounts, trial_balance: TrialBalance, cf: CashFlowStatement
) -> list[CheckResult]:
    results: list[CheckResult] = []

    diff = trial_balance.md_dal_diff
    results.append(
        CheckResult(
            nazev="Podvojnost: obrat MD = obrat DAL",
            ok=diff == 0,
            detail=f"rozdíl = {diff}",
        )
    )

    cf_diff = cf.kontrola_rozdil
    results.append(
        CheckResult(
            nazev="Výkaz CF (nepřímá metoda) = skutečný pohyb na bank. účtu",
            ok=cf_diff == 0,
            detail=f"rozdíl = {cf_diff}",
        )
    )

    missing_zakazka = [
        e
        for e in journal.entries
        if (e.md.startswith(DIRECT_COST_PREFIXES) or e.dal.startswith(REVENUE_ACCOUNT_PREFIXES))
        and (not e.zakazka or e.zakazka == NON_GAME_ZAKAZKA)
    ]
    results.append(
        CheckResult(
            nazev="Každý přímý náklad hry (518.510/520/540) a každá tržba (602) má kód hry",
            ok=not missing_zakazka,
            detail=(
                "OK"
                if not missing_zakazka
                else f"{len(missing_zakazka)} zápis(ů) bez kódu hry: "
                + ", ".join(e.cislo for e in missing_zakazka[:10])
            ),
        )
    )

    missing_stredisko = [e for e in journal.entries if not e.stredisko]
    results.append(
        CheckResult(
            nazev="Každý zápis má vyplněné středisko (VYROBA/REZIE)",
            ok=not missing_stredisko,
            detail=(
                "OK"
                if not missing_stredisko
                else f"{len(missing_stredisko)} zápis(ů) bez střediska: "
                + ", ".join(e.cislo for e in missing_stredisko[:10])
            ),
        )
    )

    unknown_accounts = sorted(
        {a for a in journal.accounts_used() if a not in chart}
    )
    results.append(
        CheckResult(
            nazev="Všechny použité účty existují v účtové osnově",
            ok=not unknown_accounts,
            detail="OK" if not unknown_accounts else f"neznámé účty: {', '.join(unknown_accounts)}",
        )
    )

    revenue_missing_klient = [
        e
        for e in journal.entries
        if e.dal.startswith(REVENUE_ACCOUNT_PREFIXES) and not e.klient
    ]
    results.append(
        CheckResult(
            nazev="Každá tržba (602) má vyplněného klienta",
            ok=not revenue_missing_klient,
            detail=(
                "OK"
                if not revenue_missing_klient
                else f"{len(revenue_missing_klient)} zápis(ů) bez klienta: "
                + ", ".join(e.cislo for e in revenue_missing_klient[:10])
            ),
        )
    )

    return results


def all_ok(results: list[CheckResult]) -> bool:
    return all(r.ok for r in results)
