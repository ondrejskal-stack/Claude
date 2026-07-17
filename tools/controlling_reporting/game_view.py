"""Pohled per hra (zakázka) a per klient — manažerský reporting z dimenzí deníku.

Přímý náklad/tržba zakázky se pozná univerzálně z dimenze: cokoli zaúčtované
na nákladový (5xx) resp. výnosový (6xx) účet a zároveň nesoucí konkrétní kód
zakázky. Nezávisí to na konkrétních číslech účtů, takže funguje na libovolné
účtové osnově (jiná firma = jiné přímé náklady, viz Metodika bod 8: "Každý
účetní zápis nese dimenze… Z toho automaticky vznikají pohledy per hra i per
klient.").
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .accounts import COST_PREFIX, REVENUE_PREFIX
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
                if e.zakazka == z and e.dal.startswith(REVENUE_PREFIX)
            ),
            Decimal(0),
        )
        prime = sum(
            (
                e.castka
                for e in journal.entries
                if e.zakazka == z and e.md.startswith(COST_PREFIX)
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
                if e.klient == k and e.dal.startswith(REVENUE_PREFIX)
            ),
            Decimal(0),
        )
        rows.append(ClientRow(klient=k, vynosy=vynosy))
    return rows
