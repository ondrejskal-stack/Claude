"""Výkaz o peněžních tocích — nepřímá metoda dle ČÚS 023 / vyhl. 500/2002 Sb.

Struktura a odvození řádků 1:1 replikují list "Výkaz CF" ze zdrojového modelu:
výsledek hospodaření se upraví o nepeněžní operace (odpisy, čisté úroky) a o
změny pracovního kapitálu (pohledávky vč. DPH, krátkodobé závazky, zásoby),
odděleně se přičtou přijaté úroky a zaplacená daň, dále investiční a finanční
činnost. Kontrolní řádek ověřuje shodu s reálným pohybem na bankovním účtu.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .accounts import (
    CASH_PREFIXES,
    DEPRECIATION_PREFIXES,
    FINANCING_PREFIXES,
    INCOME_TAX_PREFIXES,
    INTEREST_PREFIXES,
    INVENTORY_PREFIXES,
    INVESTING_PREFIXES,
    NON_CASH_RECLASS_PREFIXES,
    PAYABLE_PREFIXES,
    RECEIVABLE_PREFIXES,
)
from .journal import Journal
from .trial_balance import TrialBalance


@dataclass
class CashFlowStatement:
    opening_cash: Decimal
    vysledek_pred_zdanenim: Decimal  # Z.
    odpisy: Decimal  # A.1.1.
    cisty_urok_uprava: Decimal  # A.1.5. (odečet z výsledku, přesune se do A.4)
    zmena_pohledavek: Decimal  # A.2.1.
    zmena_zavazku: Decimal  # A.2.2.
    zmena_zasob: Decimal  # A.2.3.
    prijate_uroky: Decimal  # A.4.
    zaplacena_dan: Decimal  # A.5.
    investicni_vydaje: Decimal  # B.1.
    financni_cinnost: Decimal  # C.1.
    skutecna_zmena_bankovniho_uctu: Decimal

    @property
    def uprava_nepenezni(self) -> Decimal:  # A.1.
        return self.odpisy + self.cisty_urok_uprava

    @property
    def provozni_cf_pred_wc(self) -> Decimal:  # A.*
        return self.vysledek_pred_zdanenim + self.uprava_nepenezni

    @property
    def zmena_pracovniho_kapitalu(self) -> Decimal:  # A.2.
        return self.zmena_pohledavek + self.zmena_zavazku + self.zmena_zasob

    @property
    def provozni_cf_pred_zdanenim(self) -> Decimal:  # A.**
        return self.provozni_cf_pred_wc + self.zmena_pracovniho_kapitalu

    @property
    def cisty_provozni_cf(self) -> Decimal:  # A.***
        return self.provozni_cf_pred_zdanenim + self.prijate_uroky + self.zaplacena_dan

    @property
    def cf_investicni(self) -> Decimal:  # B.***
        return self.investicni_vydaje

    @property
    def cf_financni(self) -> Decimal:  # C.***
        return self.financni_cinnost

    @property
    def cista_zmena_penez(self) -> Decimal:  # F.
        return self.cisty_provozni_cf + self.cf_investicni + self.cf_financni

    @property
    def konecny_stav_penez(self) -> Decimal:  # R.
        return self.opening_cash + self.cista_zmena_penez

    @property
    def kontrola_rozdil(self) -> Decimal:
        """Rozdíl (F. − skutečný pohyb na 221) — musí být 0."""
        return self.cista_zmena_penez - self.skutecna_zmena_bankovniho_uctu


def build_cash_flow_statement(
    journal: Journal,
    trial_balance: TrialBalance,
    opening_cash: Decimal,
    cash_prefixes: tuple[str, ...] = CASH_PREFIXES,
) -> CashFlowStatement:
    odpisy = journal.md_turnover(DEPRECIATION_PREFIXES) - journal.dal_turnover(
        DEPRECIATION_PREFIXES
    )
    # Čisté úroky: odečteme z výsledku (přesunou se do A.4 jako přijaté/placené),
    # znaménko dle toho, zda jde o výnosový (DAL) nebo nákladový (MD) úrokový účet.
    urok_dal = journal.dal_turnover(INTEREST_PREFIXES)
    urok_md = journal.md_turnover(INTEREST_PREFIXES)
    cisty_urok_uprava = urok_md - urok_dal

    zmena_pohledavek = -(
        (journal.md_turnover(RECEIVABLE_PREFIXES) - journal.dal_turnover(RECEIVABLE_PREFIXES))
    )
    zmena_zavazku = journal.dal_turnover(PAYABLE_PREFIXES) - journal.md_turnover(PAYABLE_PREFIXES)
    zmena_zasob = -(
        journal.md_turnover(INVENTORY_PREFIXES) - journal.dal_turnover(INVENTORY_PREFIXES)
    )

    prijate_uroky = urok_dal
    zaplacena_dan = -(
        journal.md_turnover(INCOME_TAX_PREFIXES) - journal.dal_turnover(INCOME_TAX_PREFIXES)
    )

    investicni_vydaje = -_investicni_vydaje(journal)
    financni_cinnost = journal.dal_turnover(FINANCING_PREFIXES) - journal.md_turnover(
        FINANCING_PREFIXES
    )

    skutecna_zmena_bankovniho_uctu = journal.md_turnover(cash_prefixes) - journal.dal_turnover(
        cash_prefixes
    )

    return CashFlowStatement(
        opening_cash=opening_cash,
        vysledek_pred_zdanenim=trial_balance.vysledek,
        odpisy=odpisy,
        cisty_urok_uprava=cisty_urok_uprava,
        zmena_pohledavek=zmena_pohledavek,
        zmena_zavazku=zmena_zavazku,
        zmena_zasob=zmena_zasob,
        prijate_uroky=prijate_uroky,
        zaplacena_dan=zaplacena_dan,
        investicni_vydaje=investicni_vydaje,
        financni_cinnost=financni_cinnost,
        skutecna_zmena_bankovniho_uctu=skutecna_zmena_bankovniho_uctu,
    )


def _investicni_vydaje(journal: Journal) -> Decimal:
    """Peněžní výdaj na pořízení stálých aktiv (022/013), s vyloučením nepeněžní
    aktivace her proti účtu 587 (viz Metodika, bod 3)."""
    total = Decimal(0)
    for e in journal.entries:
        if e.md.startswith(INVESTING_PREFIXES) and not e.dal.startswith(
            NON_CASH_RECLASS_PREFIXES
        ):
            total += e.castka
    return total
