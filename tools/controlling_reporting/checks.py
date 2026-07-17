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
    journal: Journal,
    chart: ChartOfAccounts,
    trial_balance: TrialBalance,
    cf: CashFlowStatement,
    *,
    zakazka_required_prefixes: tuple[str, ...] | None = DIRECT_COST_PREFIXES
    + REVENUE_ACCOUNT_PREFIXES,
    require_klient_on_revenue: bool = True,
) -> list[CheckResult]:
    """
    `zakazka_required_prefixes` a `require_klient_on_revenue` odrážejí pravidla
    referenčního projektu (Metodika, Účtová osnova) — u jiné účtové osnovy/jiného
    oboru je vypni (None / False), pokud daná firma stejné pravidlo nemá
    (např. retailová hotovostní tržba bez ID klienta je normální).
    """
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
            nazev="Výkaz CF (nepřímá metoda) = skutečný pohyb na peněžních účtech",
            ok=cf_diff == 0,
            detail=f"rozdíl = {cf_diff}",
        )
    )

    if zakazka_required_prefixes:
        missing_zakazka = [
            e
            for e in journal.entries
            if (e.md.startswith(zakazka_required_prefixes) or e.dal.startswith(zakazka_required_prefixes))
            and (not e.zakazka or e.zakazka == NON_GAME_ZAKAZKA)
        ]
        results.append(
            CheckResult(
                nazev=f"Účty {', '.join(zakazka_required_prefixes)} mají vždy vyplněný kód zakázky",
                ok=not missing_zakazka,
                detail=(
                    "OK"
                    if not missing_zakazka
                    else f"{len(missing_zakazka)} zápis(ů) bez kódu zakázky: "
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

    if require_klient_on_revenue:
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
