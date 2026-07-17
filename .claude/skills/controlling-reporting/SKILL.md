---
name: controlling-reporting
description: Z účetního deníku (jeden měsíc, dvojité zápisy MD/DAL s dimenzemi středisko/zakázka/klient) vygeneruje kompletní reportingový a cash-flow balíček podle pravidel projektu Controlling — obratovou předvahu, výkaz o peněžních tocích nepřímou metodou (ČÚS 023), pohled per hra a per klient a živé kontroly konzistence. Použij, když uživatel nahraje/vloží účetní deník (CSV nebo popis zápisů) a chce z něj reporting, cash flow, předvahu, výkaz CF nebo měsíční uzávěrku.
---

# Controlling reporting & cash-flow agent

Tento skill zprovozňuje engine v `tools/controlling_reporting/`, který replikuje logiku listů
Předvaha → Výkaz CF → Pohled per hra → Kontroly konzistence ze zdrojového modelu
(`kompletni-model-herni-studio.xlsx`, viz `CLAUDE.md` a `data/01-metodika.csv` v kořeni repozitáře).
Je to obecný engine, ne přepočet jen pro červen 2026 — funguje na libovolném deníku ve stejném tvaru.

## Kdy tento skill použít

- Uživatel nahraje/vloží účetní deník (CSV, nebo textově/tabulkově zápisy MD/DAL) a chce reporting,
  cash flow, předvahu, výkaz CF, pohled per hra/klient nebo měsíční uzávěrku.
- Uživatel se ptá, zda čísla v deníku "sedí" (podvojnost, návaznost na bankovní účet, konzistence).

## Vstupní formát deníku

CSV s hlavičkou (přesně tyto názvy sloupců, pořadí nerozhoduje):

```
cislo,datum,doklad,popis,md,dal,castka,stredisko,zakazka,poznamka,klient
```

- `md`, `dal` — účty s analytikou ve tvaru `518.510` (viz `data/11-uctova-osnova.csv` / referenční osnova v `tools/controlling_reporting/data/chart_of_accounts.csv`).
- `castka` — kladné číslo (směr nese MD/DAL, ne znaménko).
- `stredisko` — `VYROBA` nebo `REZIE`.
- `zakazka` — kód hry (`HRA-RRRR-ČČČ` / `LOC-RRRR-ČČČ`) nebo `REZIE`, pokud nelze přiřadit.
- `klient` — ID klienta (`KL-ČČČ`), vyplňuje se u tržeb (602*).

Pokud uživatel dodá deník v jiném tvaru (Excel list, jiné názvy sloupců, jiná účtová osnova), nejdřív ho
převeď do tohoto CSV tvaru (přejmenuj sloupce, rozděl datum/doklad, dopočítej dimenze) — teprve pak
spusť engine. Pokud uživatel používá jinou účtovou osnovu než referenční, ulož ji jako
`ucet,nazev,poznamka` CSV a předej přes `--chart`.

## Jak to spustit

```bash
python3 -m tools.controlling_reporting run CESTA_K_DENIKU.csv \
    --opening-cash POCATECNI_STAV_BANKOVNIHO_UCTU \
    --output vystup.xlsx
```

Spouštěj z kořene repozitáře (aby `tools` bylo importovatelné jako balíček). `--opening-cash` je stav
bankovního účtu (221) na *začátku* období — u navazujícího měsíce to je konečný stav z předchozího
Výkazu CF. `--chart` je volitelná cesta k vlastní účtové osnově.

CLI vypíše shrnutí (obrat MD/DAL, výsledek hospodaření, čistý peněžní tok) a stav všech kontrol
konzistence do terminálu, a vytvoří `vystup.xlsx` s listy: Předvaha, Výkaz CF, Pohled per hra,
Pohled per klient, Kontroly konzistence.

## Co dělat s výsledkem

1. Vždy nejdřív zkontroluj **Kontroly konzistence** (`bundle.checks` / list v xlsx). Pokud něco selže:
   - **Podvojnost MD≠DAL** → v deníku je chyba (nesouhlasí částky nebo chybí protistrana zápisu).
   - **Výkaz CF ≠ pohyb na 221** → typicky špatně zaúčtovaná dimenze pracovního kapitálu nebo účet
     mimo klasifikaci (viz `accounts.py` — pokud se objeví nový typ účtu, např. jiná banka, zásoby,
     úvěr, doplň ho do příslušné prefix-skupiny v `tools/controlling_reporting/accounts.py`).
   - **Chybějící zakázka/středisko/klient** → doplň dimenzi v deníku, ne v engine.
   - **Neznámý účet** → buď překlep, nebo ho přidej do účtové osnovy.
2. Pokud kontroly selžou kvůli **nové kategorii účtu**, kterou engine nezná (např. leasing, zásoby,
   jiná měna, DPH jinak strukturované), uprav klasifikaci v `accounts.py` (prefixy
   `RECEIVABLE_PREFIXES`, `PAYABLE_PREFIXES`, `INVESTING_PREFIXES`, `FINANCING_PREFIXES`,
   `DEPRECIATION_PREFIXES`, `INTEREST_PREFIXES`, `NON_CASH_RECLASS_PREFIXES` …) — pravidla jsou tam
   centralizovaná, oprav na jednom místě a přepočítej.
3. Presentuj uživateli výsledek v duchu Metodiky: zisk ≠ hotovost (rozdíl dělá pracovní kapitál
   a odpisy), zvýrazni pohled per hra/klient pro koncentraci rizika, uveď stav kontrol.

## Rozšíření nad rámec jednoho měsíce

Engine počítá jedno účetní období (jeden deník = jeden měsíc). Pro víceměsíční přehled / cash-flow
projekci spusť engine opakovaně měsíc po měsíci a řetěz `--opening-cash` = `R.` (konečný stav) z
předchozího běhu jako `P.` dalšího. Skutečnou dopřednou projekci (plán) tento skill nedělá — ta v
referenčním modelu vychází z Budgetu a driverů (Vstupy, Kalkulace a portfolio), ne z deníku; pokud si
to uživatel přeje, je to samostatná úloha nad `data/05-budget.csv` a `data/03-vstupy.csv`.

## Testy

`python3 -m unittest tools.controlling_reporting.tests.test_engine -v` — regresní test, který ověřuje
engine proti referenčním hodnotám z `data/13-predvaha-06-2026.csv`, `data/14-vykaz-cf-06-2026.csv`
a `data/16-kontroly-konzistence.csv`. Spusť ho po jakékoli úpravě `accounts.py`/`cashflow.py`.
