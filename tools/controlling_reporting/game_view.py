"""Pohled per hra (zakázka) a per klient — manažerský reporting z dimenzí deníku."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .accounts import DIRECT_COST_PREFIXES, REVENUE_ACCOUNT_PREFIXES
from .journal import Journal

NON_GAME_ZAKAZKA = "REZIE"


@dataclass(frozen=True)
class GameRow:
    zakazka: str
    vynosy: Decimal
    prime_naklady: Decimal

    @property
    def marze(self) -> Decimal:
        return self.vynosy - self.prime_naklady


@dataclass(frozen=True)
class ClientRow:
    klient: str
    vynosy: Decimal


def build_pohled_per_hra(journal: Journal) -> list[GameRow]:
    zakazky = sorted(
        {
            e.zakazka
            for e in journal.entries
            if e.zakazka and e.zakazka != NON_GAME_ZAKAZKA
        }
    )
    rows = []
    for z in zakazky:
        vynosy = sum(
            (
                e.castka
                for e in journal.entries
                if e.zakazka == z and e.dal.startswith(REVENUE_ACCOUNT_PREFIXES)
            ),
            Decimal(0),
        )
        prime = sum(
            (
                e.castka
                for e in journal.entries
                if e.zakazka == z and e.md.startswith(DIRECT_COST_PREFIXES)
            ),
            Decimal(0),
        )
        rows.append(GameRow(zakazka=z, vynosy=vynosy, prime_naklady=prime))
    return rows


def build_pohled_per_klient(journal: Journal) -> list[ClientRow]:
    klienti = sorted({e.klient for e in journal.entries if e.klient})
    rows = []
    for k in klienti:
        vynosy = sum(
            (
                e.castka
                for e in journal.entries
                if e.klient == k and e.dal.startswith(REVENUE_ACCOUNT_PREFIXES)
            ),
            Decimal(0),
        )
        rows.append(ClientRow(klient=k, vynosy=vynosy))
    return rows
