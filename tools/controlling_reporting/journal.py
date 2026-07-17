"""Načtení a validace účetního deníku (jeden měsíc = jedno účetní období)."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_COLUMNS = {"cislo", "datum", "md", "dal", "castka"}


class JournalError(ValueError):
    """Chyba v datech deníku (nekonzistentní zápis, chybějící sloupec…)."""


@dataclass(frozen=True)
class JournalEntry:
    cislo: str
    datum: str
    doklad: str
    popis: str
    md: str
    dal: str
    castka: Decimal
    stredisko: str
    zakazka: str
    poznamka: str
    klient: str


class Journal:
    def __init__(self, entries: list[JournalEntry]):
        self.entries = entries

    @classmethod
    def load(cls, path: Path | str) -> "Journal":
        path = Path(path)
        with open(path, encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            missing = REQUIRED_COLUMNS - set(h.strip().lower() for h in (reader.fieldnames or []))
            if missing:
                raise JournalError(
                    f"Deníku chybí povinné sloupce: {', '.join(sorted(missing))}. "
                    f"Očekávané sloupce: cislo, datum, doklad, popis, md, dal, castka, "
                    f"stredisko, zakazka, poznamka, klient."
                )
            entries = []
            for i, row in enumerate(reader, start=2):
                entries.append(cls._parse_row(row, line=i))
        if not entries:
            raise JournalError("Deník neobsahuje žádné zápisy.")
        return cls(entries)

    @staticmethod
    def _parse_row(row: dict, line: int) -> JournalEntry:
        def get(key: str, default: str = "") -> str:
            v = row.get(key)
            return v.strip() if isinstance(v, str) else (default if v is None else str(v))

        md = get("md")
        dal = get("dal")
        if not md or not dal:
            raise JournalError(f"Řádek {line}: chybí účet MD nebo DAL.")
        castka_raw = get("castka")
        try:
            castka = Decimal(castka_raw.replace(" ", "").replace(",", "."))
        except (InvalidOperation, AttributeError):
            raise JournalError(f"Řádek {line}: neplatná částka '{castka_raw}'.")
        if castka <= 0:
            raise JournalError(f"Řádek {line}: částka musí být kladná (podvojnost MD/DAL nese směr).")
        return JournalEntry(
            cislo=get("cislo"),
            datum=get("datum"),
            doklad=get("doklad"),
            popis=get("popis"),
            md=md,
            dal=dal,
            castka=castka,
            stredisko=get("stredisko"),
            zakazka=get("zakazka"),
            poznamka=get("poznamka"),
            klient=get("klient"),
        )

    def total(self) -> Decimal:
        return sum((e.castka for e in self.entries), Decimal(0))

    def md_turnover(self, prefixes: str | tuple[str, ...]) -> Decimal:
        return sum(
            (e.castka for e in self.entries if _matches(e.md, prefixes)), Decimal(0)
        )

    def dal_turnover(self, prefixes: str | tuple[str, ...]) -> Decimal:
        return sum(
            (e.castka for e in self.entries if _matches(e.dal, prefixes)), Decimal(0)
        )

    def accounts_used(self) -> set[str]:
        used = set()
        for e in self.entries:
            used.add(e.md)
            used.add(e.dal)
        return used


def _matches(ucet: str, prefixes: str | tuple[str, ...]) -> bool:
    if isinstance(prefixes, str):
        prefixes = (prefixes,)
    return any(ucet == p or ucet.startswith(p) for p in prefixes)
