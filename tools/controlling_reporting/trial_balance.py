"""Obratová předvaha — SUMIF přes deník, stejně jako list Předvaha ve zdrojovém modelu."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .accounts import ChartOfAccounts, REVENUE_PREFIX, COST_PREFIX
from .journal import Journal


@dataclass(frozen=True)
class TrialBalanceRow:
    ucet: str
    nazev: str
    md: Decimal
    dal: Decimal

    @property
    def saldo(self) -> Decimal:
        return self.md - self.dal


@dataclass(frozen=True)
class TrialBalance:
    rows: list[TrialBalanceRow]

    @property
    def md_total(self) -> Decimal:
        return sum((r.md for r in self.rows), Decimal(0))

    @property
    def dal_total(self) -> Decimal:
        return sum((r.dal for r in self.rows), Decimal(0))

    @property
    def md_dal_diff(self) -> Decimal:
        """Kontrola podvojnosti — musí být 0."""
        return self.md_total - self.dal_total

    @property
    def vynosy(self) -> Decimal:
        """Výnosy (6xx): DAL - MD, přes všechny účty tř. 6."""
        return sum(
            ((r.dal - r.md) for r in self.rows if r.ucet.startswith(REVENUE_PREFIX)), Decimal(0)
        )

    @property
    def naklady(self) -> Decimal:
        """Náklady (5xx): MD - DAL, přes všechny účty tř. 5."""
        return sum(
            ((r.md - r.dal) for r in self.rows if r.ucet.startswith(COST_PREFIX)), Decimal(0)
        )

    @property
    def vysledek(self) -> Decimal:
        """Výsledek hospodaření před zdaněním = výnosy - náklady."""
        return self.vynosy - self.naklady


def build_trial_balance(journal: Journal, chart: ChartOfAccounts) -> TrialBalance:
    accounts = sorted(journal.accounts_used())
    rows = [
        TrialBalanceRow(
            ucet=ucet,
            nazev=chart.name(ucet),
            md=journal.md_turnover(ucet),
            dal=journal.dal_turnover(ucet),
        )
        for ucet in accounts
    ]
    return TrialBalance(rows=rows)
