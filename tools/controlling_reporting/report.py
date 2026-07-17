"""Orchestrace: z deníku sestaví kompletní reportingový a cash-flow balíček."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .accounts import CASH_PREFIXES, DIRECT_COST_PREFIXES, REVENUE_ACCOUNT_PREFIXES, ChartOfAccounts
from .cashflow import CashFlowStatement, build_cash_flow_statement
from .checks import CheckResult, all_ok, run_checks
from .game_view import ClientRow, GameRow, build_pohled_per_hra, build_pohled_per_klient
from .journal import Journal
from .trial_balance import TrialBalance, build_trial_balance

HEADER_FILL = PatternFill(start_color="FFDCE6F1", end_color="FFDCE6F1", fill_type="solid")
BOLD = Font(bold=True)


@dataclass
class ReportBundle:
    journal: Journal
    chart: ChartOfAccounts
    trial_balance: TrialBalance
    cash_flow: CashFlowStatement
    per_hra: list[GameRow]
    per_klient: list[ClientRow]
    checks: list[CheckResult]

    @property
    def vsechny_kontroly_ok(self) -> bool:
        return all_ok(self.checks)


def build_report(
    journal_path: Path | str,
    opening_cash: Decimal,
    chart_path: Path | str | None = None,
    cash_prefixes: tuple[str, ...] = CASH_PREFIXES,
    zakazka_required_prefixes: tuple[str, ...] | None = DIRECT_COST_PREFIXES
    + REVENUE_ACCOUNT_PREFIXES,
    require_klient_on_revenue: bool = True,
) -> ReportBundle:
    journal = Journal.load(journal_path)
    chart = ChartOfAccounts.load(chart_path)
    trial_balance = build_trial_balance(journal, chart)
    cash_flow = build_cash_flow_statement(journal, trial_balance, opening_cash, cash_prefixes)
    per_hra = build_pohled_per_hra(journal)
    per_klient = build_pohled_per_klient(journal)
    checks = run_checks(
        journal,
        chart,
        trial_balance,
        cash_flow,
        zakazka_required_prefixes=zakazka_required_prefixes,
        require_klient_on_revenue=require_klient_on_revenue,
    )
    return ReportBundle(
        journal=journal,
        chart=chart,
        trial_balance=trial_balance,
        cash_flow=cash_flow,
        per_hra=per_hra,
        per_klient=per_klient,
        checks=checks,
    )


def _autosize(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _header_row(ws, row: int, values: list[str]) -> None:
    for col, val in enumerate(values, start=1):
        cell = ws.cell(row=row, column=col, value=val)
        cell.font = BOLD
        cell.fill = HEADER_FILL


def write_workbook(bundle: ReportBundle, output_path: Path | str) -> None:
    wb = Workbook()

    ws = wb.active
    ws.title = "Předvaha"
    ws.append(["OBRATOVÁ PŘEDVAHA"])
    ws["A1"].font = Font(bold=True, size=13)
    _header_row(ws, 3, ["Účet", "Název", "Obrat MD (Kč)", "Obrat DAL (Kč)", "Saldo MD−DAL (Kč)"])
    r = 4
    for row in bundle.trial_balance.rows:
        ws.append([row.ucet, row.nazev, float(row.md), float(row.dal), float(row.saldo)])
        r += 1
    ws.append([])
    ws.append(["CELKEM", "", float(bundle.trial_balance.md_total), float(bundle.trial_balance.dal_total),
               float(bundle.trial_balance.md_dal_diff)])
    for c in (3, 5):
        ws.cell(row=ws.max_row, column=c).font = BOLD
    ws.append([])
    ws.append(["Výnosy (6xx)", float(bundle.trial_balance.vynosy)])
    ws.append(["Náklady (5xx)", float(bundle.trial_balance.naklady)])
    ws.append(["Výsledek hospodaření", float(bundle.trial_balance.vysledek)])
    _autosize(ws, [14, 42, 16, 16, 18])

    ws2 = wb.create_sheet("Výkaz CF")
    cf = bundle.cash_flow
    ws2.append(["PŘEHLED O PENĚŽNÍCH TOCÍCH — nepřímá metoda (ČÚS 023 / vyhl. 500/2002 Sb.)"])
    ws2["A1"].font = Font(bold=True, size=13)
    _header_row(ws2, 3, ["Ozn.", "Položka", "Kč"])
    rows_cf = [
        ("P.", "Stav peněžních prostředků na začátku období", cf.opening_cash),
        ("", "PENĚŽNÍ TOKY Z PROVOZNÍ ČINNOSTI", None),
        ("Z.", "Výsledek hospodaření před zdaněním", cf.vysledek_pred_zdanenim),
        ("A.1.", "Úpravy o nepeněžní operace", cf.uprava_nepenezni),
        ("A.1.1.", "  Odpisy stálých aktiv", cf.odpisy),
        ("A.1.5.", "  Vyúčtované výnosové (−) / nákladové (+) úroky", cf.cisty_urok_uprava),
        ("A.*", "Čistý provozní CF před změnami pracovního kapitálu", cf.provozni_cf_pred_wc),
        ("A.2.", "Změny stavu nepeněžních složek pracovního kapitálu", cf.zmena_pracovniho_kapitalu),
        ("A.2.1.", "  Změna stavu pohledávek (vč. DPH)", cf.zmena_pohledavek),
        ("A.2.2.", "  Změna stavu krátkodobých závazků", cf.zmena_zavazku),
        ("A.2.3.", "  Změna stavu zásob", cf.zmena_zasob),
        ("A.**", "Čistý provozní CF před zdaněním", cf.provozni_cf_pred_zdanenim),
        ("A.4.", "Přijaté úroky", cf.prijate_uroky),
        ("A.5.", "Zaplacená daň z příjmů právnických osob", cf.zaplacena_dan),
        ("A.***", "ČISTÝ PENĚŽNÍ TOK Z PROVOZNÍ ČINNOSTI", cf.cisty_provozni_cf),
        ("", "PENĚŽNÍ TOKY Z INVESTIČNÍ ČINNOSTI", None),
        ("B.1.", "Výdaje spojené s nabytím stálých aktiv", cf.investicni_vydaje),
        ("B.***", "ČISTÝ PENĚŽNÍ TOK Z INVESTIČNÍ ČINNOSTI", cf.cf_investicni),
        ("", "PENĚŽNÍ TOKY Z FINANČNÍ ČINNOSTI", None),
        ("C.1.", "Změna stavu závazků z financování", cf.financni_cinnost),
        ("C.***", "ČISTÝ PENĚŽNÍ TOK Z FINANČNÍ ČINNOSTI", cf.cf_financni),
        ("F.", "ČISTÉ ZVÝŠENÍ / SNÍŽENÍ PENĚŽNÍCH PROSTŘEDKŮ", cf.cista_zmena_penez),
        ("R.", "Stav peněžních prostředků na konci období", cf.konecny_stav_penez),
        ("", "", None),
        ("", "KONTROLA: rozdíl proti skutečnému pohybu na bank. účtu (musí být 0)", cf.kontrola_rozdil),
    ]
    for ozn, popis, hodnota in rows_cf:
        ws2.append([ozn, popis, None if hodnota is None else float(hodnota)])
        if hodnota is None:
            ws2.cell(row=ws2.max_row, column=2).font = BOLD
    _autosize(ws2, [10, 55, 18])

    ws3 = wb.create_sheet("Pohled per hra")
    _header_row(ws3, 1, ["Zakázka (hra)", "Výnosy (Kč)", "Přímé náklady (Kč)", "Marže (Kč)"])
    for row in bundle.per_hra:
        ws3.append([row.zakazka, float(row.vynosy), float(row.prime_naklady), float(row.marze)])
    _autosize(ws3, [18, 16, 18, 16])

    ws4 = wb.create_sheet("Pohled per klient")
    _header_row(ws4, 1, ["Klient (ID)", "Výnosy (Kč)"])
    for row in bundle.per_klient:
        ws4.append([row.klient, float(row.vynosy)])
    _autosize(ws4, [14, 16])

    ws5 = wb.create_sheet("Kontroly konzistence")
    _header_row(ws5, 1, ["#", "Kontrola", "Status", "Detail"])
    for i, chk in enumerate(bundle.checks, start=1):
        ws5.append([i, chk.nazev, "✓ OK" if chk.ok else "✗ CHYBA", chk.detail])
    ws5.append([])
    ws5.append(["", "CELKOVÝ STAV", "✓ VŠE KONZISTENTNÍ" if bundle.vsechny_kontroly_ok else "✗ ZKONTROLUJTE CHYBY", ""])
    ws5.cell(row=ws5.max_row, column=2).font = BOLD
    ws5.cell(row=ws5.max_row, column=3).font = BOLD
    _autosize(ws5, [4, 55, 24, 60])

    wb.save(output_path)
