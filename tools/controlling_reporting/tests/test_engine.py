"""Regresní test: engine musí na červnovém deníku 2026 reprodukovat přesně
hodnoty z referenčního modelu (Předvaha 06-2026, Výkaz CF 06-2026, Kontroly
konzistence)."""
import unittest
from decimal import Decimal
from pathlib import Path

from tools.controlling_reporting.report import build_report

DATA_DIR = Path(__file__).parent.parent / "data"


class TestAgainstReferenceModel(unittest.TestCase):
    def setUp(self):
        self.bundle = build_report(
            DATA_DIR / "sample_journal_2026-06.csv",
            opening_cash=Decimal(6_000_000),
        )

    def test_trial_balance_totals(self):
        tb = self.bundle.trial_balance
        self.assertEqual(tb.md_total, Decimal(9_424_930))
        self.assertEqual(tb.dal_total, Decimal(9_424_930))
        self.assertEqual(tb.md_dal_diff, Decimal(0))
        self.assertEqual(tb.vynosy, Decimal(3_105_800))
        self.assertEqual(tb.naklady, Decimal(2_842_540))
        self.assertEqual(tb.vysledek, Decimal(263_260))

    def test_cash_flow_statement(self):
        cf = self.bundle.cash_flow
        self.assertEqual(cf.opening_cash, Decimal(6_000_000))
        self.assertEqual(cf.vysledek_pred_zdanenim, Decimal(263_260))
        self.assertEqual(cf.odpisy, Decimal(55_000))
        self.assertEqual(cf.cisty_urok_uprava, Decimal(-800))
        self.assertEqual(cf.uprava_nepenezni, Decimal(54_200))
        self.assertEqual(cf.provozni_cf_pred_wc, Decimal(317_460))
        self.assertEqual(cf.zmena_pohledavek, Decimal(-1_051_820))
        self.assertEqual(cf.zmena_zavazku, Decimal(1_961_340))
        self.assertEqual(cf.zmena_zasob, Decimal(0))
        self.assertEqual(cf.zmena_pracovniho_kapitalu, Decimal(909_520))
        self.assertEqual(cf.provozni_cf_pred_zdanenim, Decimal(1_226_980))
        self.assertEqual(cf.prijate_uroky, Decimal(800))
        self.assertEqual(cf.zaplacena_dan, Decimal(0))
        self.assertEqual(cf.cisty_provozni_cf, Decimal(1_227_780))
        self.assertEqual(cf.cf_investicni, Decimal(0))
        self.assertEqual(cf.cf_financni, Decimal(0))
        self.assertEqual(cf.cista_zmena_penez, Decimal(1_227_780))
        self.assertEqual(cf.konecny_stav_penez, Decimal(7_227_780))
        self.assertEqual(cf.kontrola_rozdil, Decimal(0))

    def test_pohled_per_hra(self):
        by_zakazka = {r.zakazka: r for r in self.bundle.per_hra}
        self.assertEqual(by_zakazka["HRA-2025-008"].vynosy, Decimal(1_320_000))
        self.assertEqual(by_zakazka["HRA-2026-012"].vynosy, Decimal(565_000))
        self.assertEqual(by_zakazka["HRA-2026-012"].prime_naklady, Decimal(40_000))
        self.assertEqual(by_zakazka["HRA-2026-014"].prime_naklady, Decimal(741_000))

    def test_pohled_per_klient(self):
        by_klient = {r.klient: r for r in self.bundle.per_klient}
        self.assertEqual(by_klient["KL-001"].vynosy, Decimal(985_000))
        self.assertEqual(by_klient["KL-002"].vynosy, Decimal(1_000_000))

    def test_all_checks_pass(self):
        self.assertTrue(self.bundle.vsechny_kontroly_ok)
        for chk in self.bundle.checks:
            self.assertTrue(chk.ok, f"selhala kontrola: {chk.nazev} ({chk.detail})")


class TestJournalValidation(unittest.TestCase):
    def test_missing_columns_raises(self):
        import csv
        import tempfile

        from tools.controlling_reporting.journal import Journal, JournalError

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f:
            w = csv.writer(f)
            w.writerow(["cislo", "datum", "md", "dal"])  # chybí castka
            w.writerow(["1", "01.01.", "501", "321"])
            path = f.name
        with self.assertRaises(JournalError):
            Journal.load(path)

    def test_unbalanced_entry_side_missing_raises(self):
        import csv
        import tempfile

        from tools.controlling_reporting.journal import Journal, JournalError

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f:
            w = csv.writer(f)
            w.writerow(["cislo", "datum", "doklad", "popis", "md", "dal", "castka", "stredisko", "zakazka", "poznamka", "klient"])
            w.writerow(["1", "01.01.", "FP-1", "test", "", "321.100", "100", "REZIE", "REZIE", "", ""])
            path = f.name
        with self.assertRaises(JournalError):
            Journal.load(path)


if __name__ == "__main__":
    unittest.main()
