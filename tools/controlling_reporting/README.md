# controlling_reporting

Engine, který ze vstupního účetního deníku (jeden měsíc, podvojné zápisy MD/DAL s dimenzemi
středisko / zakázka / klient) vygeneruje:

- **Obratovou předvahu** (SUMIF MD/DAL po účtech, rychlý P&L výnosy/náklady/výsledek)
- **Výkaz o peněžních tocích** — nepřímá metoda dle ČÚS 023 / vyhl. 500/2002 Sb.
- **Pohled per hra** (výnosy a přímé náklady dle kódu hry) a **per klient**
- **Kontroly konzistence** (podvojnost, návaznost výkazu CF na skutečný pohyb bankovního účtu,
  povinné dimenze, existence účtů v osnově)

Logika je generalizací pravidel popsaných v `../../CLAUDE.md` a `../../data/01-metodika.csv`
(referenční projekt — finanční model herního studia) — viz zejména `accounts.py`, kde jsou
centralizovaná pravidla, které účty jsou pohledávky/závazky/investice/odpisy/úroky apod.

## Použití

```bash
# z kořene repozitáře
python3 -m tools.controlling_reporting run tools/controlling_reporting/data/sample_journal_2026-06.csv \
    --opening-cash 6000000 \
    --output vystup.xlsx
```

Vstupní CSV deníku musí mít sloupce:
`cislo,datum,doklad,popis,md,dal,castka,stredisko,zakazka,poznamka,klient`

Volitelně lze předat vlastní účtovou osnovu přes `--chart ucty.csv` (sloupce `ucet,nazev,poznamka`),
jinak se použije výchozí `data/chart_of_accounts.csv` (odvozená z referenčního projektu).

## Testy

```bash
python3 -m unittest tools.controlling_reporting.tests.test_engine -v
```

Regresní test ověřuje, že engine na vzorovém deníku (`data/sample_journal_2026-06.csv`, shodný
s `../../data/12-denik-06-2026.csv`) reprodukuje přesně hodnoty ze zdrojového modelu
(`../../data/13-predvaha-06-2026.csv`, `../../data/14-vykaz-cf-06-2026.csv`).

## Struktura

| Soubor | Účel |
|---|---|
| `accounts.py` | Účtová osnova + klasifikace účtů do skupin (odpisy, úroky, pohledávky, závazky, investice, financování, nepeněžní přeúčtování) |
| `journal.py` | Načtení a validace deníku |
| `trial_balance.py` | Obratová předvaha + rychlý P&L |
| `cashflow.py` | Výkaz CF nepřímou metodou |
| `game_view.py` | Pohled per hra / per klient |
| `checks.py` | Kontroly konzistence |
| `report.py` | Orchestrace + generování `.xlsx` |
| `cli.py` / `__main__.py` | Příkazová řádka |

## Rozšiřování na jiný účetní rozvrh

Pokud nový deník používá jiné účty (jiné odpisové účty, zásoby, úvěry, leasing…), doplň příslušné
prefixy do `accounts.py` (`DEPRECIATION_PREFIXES`, `INTEREST_PREFIXES`, `RECEIVABLE_PREFIXES`,
`PAYABLE_PREFIXES`, `INVENTORY_PREFIXES`, `INVESTING_PREFIXES`, `FINANCING_PREFIXES`,
`NON_CASH_RECLASS_PREFIXES`, `INCOME_TAX_PREFIXES`). Zbytek enginu je na těchto pravidlech
nezávislý a přepočítá se automaticky.
