# Finanční model herního studia (B2B licencování her — royalty z GGR)

Kompletní finanční model fiktivního herního studia (testovací úkol na pozici ekonoma): 15 IČO vývojářů/grafiků/ops + 5 HPP,
~65 živých her licencovaných 7 klientům (největší Sazka), tržby = recurring royalty z GGR. Měna CZK, rok 2026
(leden–červen = skutečnost, červenec–prosinec = plán).

## Struktura repozitáře
- `kompletni-model-herni-studio.xlsx` — zdroj pravdy (16 listů, ~1 260 vzorců)
- `data/*.csv` — vypočtené hodnoty každého listu (řádek = číslo řádku v Excelu, sloupce = A, B, C…)
- `vzorce/*.csv` — všechny vzorce (buňka, vzorec, vypočtená hodnota) — z nich je čitelná celá logika vazeb

## Mapa listů
| List v Excelu | Hodnoty | Vzorce |
|---|---|---|
| Metodika | `data/01-metodika.csv` | `vzorce/01-metodika.csv` |
| Dashboard | `data/02-dashboard.csv` | `vzorce/02-dashboard.csv` |
| Vstupy | `data/03-vstupy.csv` | `vzorce/03-vstupy.csv` |
| Kalkulace a portfolio | `data/04-kalkulace-a-portfolio.csv` | `vzorce/04-kalkulace-a-portfolio.csv` |
| Budget | `data/05-budget.csv` | `vzorce/05-budget.csv` |
| Plán vs. skutečnost | `data/06-plan-vs-skutecnost.csv` | `vzorce/06-plan-vs-skutecnost.csv` |
| Rozpad tržeb 2026 | `data/07-rozpad-trzeb-2026.csv` | `vzorce/07-rozpad-trzeb-2026.csv` |
| Cash-flow 6M | `data/08-cash-flow-6m.csv` | `vzorce/08-cash-flow-6m.csv` |
| Měsíční uzávěrka | `data/09-mesicni-uzaverka.csv` | `vzorce/09-mesicni-uzaverka.csv` |
| Číselníky | `data/10-ciselniky.csv` | `vzorce/10-ciselniky.csv` |
| Účtová osnova | `data/11-uctova-osnova.csv` | `vzorce/11-uctova-osnova.csv` |
| Deník 06-2026 | `data/12-denik-06-2026.csv` | `vzorce/12-denik-06-2026.csv` |
| Předvaha 06-2026 | `data/13-predvaha-06-2026.csv` | `vzorce/13-predvaha-06-2026.csv` |
| Výkaz CF 06-2026 | `data/14-vykaz-cf-06-2026.csv` | `vzorce/14-vykaz-cf-06-2026.csv` |
| Pohled per hra | `data/15-pohled-per-hra.csv` | `vzorce/15-pohled-per-hra.csv` |
| Kontroly konzistence | `data/16-kontroly-konzistence.csv` | `vzorce/16-kontroly-konzistence.csv` |

## Logický tok (každé číslo má JEDNO místo vzniku, jinde jen vzorce)
Dashboard → Vstupy (mzdová tabulka, detailní rozpočet 22 položek, hodinové sazby, OH přirážka)
→ Kalkulace a portfolio (přímý/plný náklad hry; kvartální portfolio 10 her, payback, WIN/SOLID/SURVIVOR/BUST)
→ Budget (jeden závazný plán: drivery → výnosy A/B/C, blok A rozpadlý na 5 klientů, náklady po položkách)
→ Rozpad tržeb 2026 (ACT z fakturace + plán tažený z Budgetu) → Cash-flow 6M (projekce VII–XII, DSO 1 měsíc, provozní/investiční část)
→ Deník 06-2026 (49 zápisů, dimenze: účet × středisko × zakázka=ID hry × klient=ID) → Předvaha → Výkaz CF (nepřímá metoda)
→ Pohled per hra → Plán vs. skutečnost → Měsíční uzávěrka (proces D+1 až D+10) → Kontroly konzistence (17 živých kontrol).

## Klíčové drivery (žluté buňky v Excelu)
- Vstupy: B18 produktivní hodiny (130/měs), B32 odpisový pool her (2 640 000; hry žijící 3+ let, odpis 48 měs.)
- Budget: B5–B12 (živé hry 60 +1/měs; GGR/hra 448 000 +0,5 %/měs; sazba royalty 10 %; kohorty 90 000 +15 000/měs),
  D11:F11 měsíce akvizice kohort (1, 4, 11), B18:B22 podíly klientů na bloku A (Sazka 40 %)
- Cash-flow: B4 hotovost k 1. 6. (6 000 000), B7 DSO (1 měsíc), B8 DPH kvartálně (550 000)

## Účetní a kalkulační zásady (detail: list Metodika)
1. Vývoj fakturuje jako IČO s kódem hry → přímé náklady her jsou přímo v účetnictví (518.510/520/540).
2. Plný náklad hry = přímý + OH přirážka (606,4 Kč/h); ODPISY her do přirážky NEVSTUPUJÍ (duplikovaly by práci vývojářů).
3. Hry se aktivují při vzniku proti 587; odpisový pool = hry žijící 3+ roky, doba 48 měsíců; odpisy jsou nepeněžní (add-back v CF).
4. Tržby: A (stávající × stávající, royalty z GGR, 5 klientů), B (nové portfolio), C (kohorty nových klientů — výnos běží a roste celý rok).
5. Známá zjednodušení: model je před daní z příjmů PO; inkasa bez DPH toku; kurz EUR neřešen.

## Konvence barev v Excelu
Modrý text = vstup k úpravě · černý = vzorec · zelený = odkaz na jiný list · žlutá výplň = klíčový driver / důležitá poznámka.

## Pravidlo pro úpravy
Po JAKÉKOLI změně zkontrolovat list „Kontroly konzistence" — všech 17 kontrol musí být ✓ (celkový semafor „VŠE KONZISTENTNÍ").
Při úpravě přes skript: přepočet vzorců nutný (LibreOffice headless / recalc), openpyxl vzorce nepočítá.
