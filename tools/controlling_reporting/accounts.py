"""Účtová osnova: načtení a klasifikace účtů."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CHART_PATH = Path(__file__).parent / "data" / "chart_of_accounts.csv"

# Předpony účtových tříd / skupin používané v pravidlech CF a reportingu
# (viz Metodika a Účtová osnova referenčního modelu).
DEPRECIATION_PREFIXES = ("551",)
INTEREST_PREFIXES = ("662", "662.100")
RECEIVABLE_PREFIXES = ("311", "343")
PAYABLE_PREFIXES = ("321", "331", "336", "342")
INVENTORY_PREFIXES = ("112", "132")
INVESTING_PREFIXES = ("022", "013")
FINANCING_PREFIXES = ("461", "231", "241", "249")
NON_CASH_RECLASS_PREFIXES = ("587",)  # aktivace hry proti 013 — nepeněžní
INCOME_TAX_PREFIXES = ("341", "381.100")
REVENUE_PREFIX = "6"
COST_PREFIX = "5"
# Výchozí (referenční projekt herního studia): přímý náklad hry vždy nese
# konkrétní IČO-subdodavatelské účty, tržba vždy 602. U jiné účtové osnovy
# (viz Remy design s.r.o. — nábytkářská výroba) tohle neplatí; per-zakázka
# pohled proto v `game_view.py` nepoužívá tyto konkrétní účty, ale obecné
# třídy REVENUE_PREFIX/COST_PREFIX v kombinaci s vyplněnou dimenzí Zakázka.
DIRECT_COST_PREFIXES = ("518.510", "518.520", "518.540")
REVENUE_ACCOUNT_PREFIXES = ("602",)
# Peněžní prostředky a ekvivalenty pro účely Výkazu CF. Referenční projekt má
# jen bankovní účet (221); firmy s pokladnou (211) ji sem musí přidat, jinak
# kontrola CF vs. skutečný pohyb peněz neprojde (viz report.build_report
# parametr cash_prefixes).
CASH_PREFIXES = ("221",)
BANK_PREFIXES = CASH_PREFIXES  # zpětně kompatibilní alias


@dataclass(frozen=True)
class Account:
    ucet: str
    nazev: str
    poznamka: str = ""


class ChartOfAccounts:
    def __init__(self, accounts: dict[str, Account]):
        self._accounts = accounts

    @classmethod
    def load(cls, path: Path | str | None = None) -> "ChartOfAccounts":
        path = Path(path) if path else DEFAULT_CHART_PATH
        accounts: dict[str, Account] = {}
        with open(path, encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                ucet = row["ucet"].strip()
                accounts[ucet] = Account(
                    ucet=ucet,
                    nazev=row.get("nazev", "").strip(),
                    poznamka=row.get("poznamka", "").strip(),
                )
        return cls(accounts)

    def name(self, ucet: str) -> str:
        acc = self._accounts.get(ucet)
        if acc:
            return acc.nazev
        return ""

    def __contains__(self, ucet: str) -> bool:
        return ucet in self._accounts

    def all_accounts(self) -> list[Account]:
        return sorted(self._accounts.values(), key=lambda a: a.ucet)


def matches_prefix(ucet: str, prefixes: tuple[str, ...]) -> bool:
    return any(ucet == p or ucet.startswith(p) for p in prefixes)
