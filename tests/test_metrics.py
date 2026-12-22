"""Step 1 tests: the metrics are right, and DSO matches collections-agent.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from dso_agent import calc, engine
from dso_agent.data import DataError, load

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = json.loads((ROOT / "tests/reference/collections_agent_sample_run.json").read_text())


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = load(ROOT / "data")
        cls.a = engine.analyze(cls.ds, "TEST")
        cls.p = cls.a["portfolio"]


# ------------------------------------------- ties to collections-agent ------
class TestMatchesCollectionsAgent(Base):
    ref = REFERENCE["portfolio"]

    def test_same_input_files(self):
        # gl_balance.csv is this repo's own; collections-agent doesn't use it
        shared = {k: v for k, v in self.ds.file_hashes.items() if k != "gl_balance.csv"}
        self.assertEqual(shared, REFERENCE["input_hashes"])
        self.assertEqual(self.a["as_of"], REFERENCE["as_of"])

    def test_headline_dso_numbers_match(self):
        for k in ("dso", "best_possible_dso", "average_days_delinquent"):
            self.assertEqual(self.p[k], self.ref[k], k)

    def test_balances_sales_and_aging_match_to_the_cent(self):
        for k in ("total_ar", "current", "past_due", "pct_past_due", "aging"):
            self.assertEqual(self.p[k], self.ref[k], k)
        self.assertEqual(self.p["sales_90d"], self.ref["sales_last_90d"])

    def test_all_six_trend_months_match(self):
        ours = [{"period_end": t["period_end"], "ar_balance": t["total_ar"],
                 "sales_90d": t["sales_90d"], "dso": t["dso"]} for t in self.a["trend"]]
        self.assertEqual(ours, self.ref["dso_trend"])


# ------------------------------------------------ math checked by hand ------
class TestFormulas(unittest.TestCase):
    AS_OF = date(2026, 10, 31)          # window starts 2026-08-02

    def inv(self, amount, billed, due, paid=None, still_open=None):
        return {"amount": float(amount), "invoice_date": date(2026, *billed),
                "due_date": date(2026, *due), "paid_date": date(2026, *paid) if paid else None,
                "open_amount": float(still_open if still_open is not None else (0 if paid else amount))}

    def test_small_worked_example(self):
        m = calc.metrics_at([
            self.inv(100, (7, 1), (7, 31), paid=(9, 1)),     # owed at the start, collected
            self.inv(200, (7, 15), (8, 14)),                 # owed at the start, still past due
            self.inv(300, (9, 1), (10, 1), paid=(10, 5)),    # billed and collected in the window
            self.inv(600, (10, 15), (11, 14)),               # billed in the window, not due yet
        ], self.AS_OF)
        self.assertEqual((m["beginning_ar"], m["sales_90d"], m["total_ar"], m["current"]),
                         (300, 900, 800, 600))
        self.assertEqual(m["dso"], 80.0)                     # 800 / 900 x 90
        self.assertEqual(m["best_possible_dso"], 60.0)       # 600 / 900 x 90
        self.assertEqual(m["average_days_delinquent"], 20.0)
        self.assertEqual((m["collected"], m["collectible"]), (400, 600))
        self.assertEqual(m["collection_effectiveness_index"], 66.7)   # 400 / 600

    def test_cei_is_100_when_nothing_is_past_due(self):
        self.assertEqual(calc.cei(500, 1000, 400, 400), 100.0)

    def test_cei_is_0_when_nothing_was_collected(self):
        self.assertEqual(calc.cei(500, 1000, 1500, 600), 0.0)

    def test_no_sales_or_nothing_collectible_gives_no_number(self):
        self.assertIsNone(calc.dso(100, 0, 90))
        self.assertIsNone(calc.cei(0, 100, 100, 100))
        m = calc.metrics_at([self.inv(100, (1, 1), (1, 31))], self.AS_OF)
        self.assertIsNone(m["dso"])
        self.assertIsNone(m["average_days_delinquent"])

    def test_due_today_is_current_and_due_yesterday_is_past_due(self):
        self.assertEqual(calc.bucket(calc.days_past_due(self.AS_OF, self.AS_OF)), "current")
        self.assertEqual(calc.bucket(calc.days_past_due(date(2026, 10, 30), self.AS_OF)), "1-30")

    def test_bucket_edges(self):
        self.assertEqual([calc.bucket(n) for n in (30, 31, 60, 61, 90, 91)],
                         ["1-30", "31-60", "31-60", "61-90", "61-90", "90+"])

    def test_window_leaves_out_its_first_day_and_includes_its_last(self):
        first = self.AS_OF - timedelta(days=90)
        invs = [self.inv(1, (first.month, first.day), (12, 1)), self.inv(10, (10, 31), (12, 1))]
        self.assertEqual(calc.sales_between(invs, first, self.AS_OF), 10)

    def test_month_ends_cross_a_year(self):
        self.assertEqual(calc.month_ends(date(2026, 2, 28), 4),
                         [date(2025, 11, 30), date(2025, 12, 31), date(2026, 1, 31), date(2026, 2, 28)])


# ------------------------------------------- the demo data ties together ----
class TestPortfolioTies(Base):
    def test_open_ar_ties_to_input_file(self):
        with open(ROOT / "data/ar_aging.csv") as f:
            total = sum(float(r["open_amount"]) for r in csv.DictReader(f))
        self.assertAlmostEqual(self.p["total_ar"], total, places=2)

    def test_collected_ties_to_payment_file(self):
        """CEI infers collections from balances. Check against the actual payments."""
        with open(ROOT / "data/payment_history.csv") as f:
            paid = sum(float(r["paid_amount"]) for r in csv.DictReader(f)
                       if self.p["window_start"] < r["paid_date"] <= self.p["period_end"])
        self.assertAlmostEqual(self.p["collected"], paid, places=2)

    def test_aging_adds_up_to_total_ar_every_month(self):
        for t in self.a["trend"]:
            self.assertAlmostEqual(sum(t["aging"].values()), t["total_ar"], places=1)

    def test_cei_expected_value(self):
        self.assertEqual(self.p["collection_effectiveness_index"], 64.6)


# ----------------------------------------------------- bad data stops it ----
class TestBadDataStopsTheRun(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "data", self.tmp / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rows(self, name):
        with open(self.tmp / "data" / name, newline="") as f:
            return list(csv.DictReader(f))

    def save(self, name, rows):
        with open(self.tmp / "data" / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def assert_rejected(self, name, change, message):
        rows = self.rows(name)
        change(rows)
        self.save(name, rows)
        with self.assertRaisesRegex(DataError, message):
            load(self.tmp / "data")

    def test_missing_file(self):
        (self.tmp / "data/disputes.csv").unlink()
        with self.assertRaisesRegex(DataError, "Missing input file"):
            load(self.tmp / "data")

    def test_bad_values_in_open_invoices(self):
        for col, value, message in [
            ("open_amount", "-5", "zero or negative"),
            ("open_amount", "abc", "non-numeric"),
            ("open_amount", "nan", "non-numeric"),
            ("open_amount", "999999999", "exceeds original"),
            ("invoice_date", "10/07/2026", "invalid invoice_date"),
            ("due_date", "2026-01-01", "due before"),
            ("customer_id", "C-9999", "unknown customer"),
            ("as_of_date", "2026-09-30", "mixes as-of dates"),
            ("currency", "EUR", "mixed currencies"),
        ]:
            with self.subTest(col=col, value=value):
                shutil.copy(ROOT / "data/ar_aging.csv", self.tmp / "data/ar_aging.csv")
                self.assert_rejected("ar_aging.csv", lambda r: r[0].update({col: value}), message)

    def test_invoice_dated_after_as_of(self):
        self.assert_rejected("ar_aging.csv", lambda r: r[0].update(
            invoice_date="2026-11-05", due_date="2026-12-20"), "after the as-of date")

    def test_payment_dated_after_as_of(self):
        self.assert_rejected("payment_history.csv", lambda r: r[0].update(paid_date="2026-11-05"),
                             "paid after")

    def test_duplicate_invoices(self):
        self.assert_rejected("ar_aging.csv", lambda r: r.append(dict(r[0])), "duplicate")

    def test_invoice_both_open_and_paid(self):
        open_id = self.rows("ar_aging.csv")[0]["invoice_id"]
        self.assert_rejected("payment_history.csv", lambda r: r[0].update(invoice_id=open_id),
                             "both open and paid")

    def test_command_line_reports_the_problem_and_writes_nothing(self):
        (self.tmp / "data/disputes.csv").unlink()
        r = subprocess.run([sys.executable, "-m", "dso_agent", "analyze", "--data",
                            str(self.tmp / "data"), "--out", str(self.tmp / "out")],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("DATA ERROR", r.stderr)
        self.assertFalse((self.tmp / "out").exists())


class TestCommandLine(unittest.TestCase):
    def test_analyze_writes_the_numbers_it_prints(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-m", "dso_agent", "analyze", "--out", tmp],
                               cwd=ROOT, capture_output=True, text=True, check=True)
            run = (Path(tmp) / "runs/LATEST").read_text()
            saved = json.loads((Path(tmp) / "runs" / run / "analysis.json").read_text())
        self.assertIn(f"DSO {saved['portfolio']['dso']} ", r.stdout)
        self.assertEqual(saved["portfolio"]["dso"], 74.4)


if __name__ == "__main__":
    unittest.main()
