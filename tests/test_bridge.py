"""Step 2 tests: the DSO change bridge adds up and blames the right thing.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import csv
import unittest
from datetime import date
from itertools import combinations
from pathlib import Path

from dso_agent import bridge, calc, engine
from dso_agent.data import load

ROOT = Path(__file__).resolve().parent.parent
START, END = date(2026, 6, 30), date(2026, 9, 30)     # two windows that do not overlap


def inv(cid, amount, billed, due, paid=None, still_open=None):
    return {"customer_id": cid, "invoice_id": f"{cid}-{billed}", "amount": float(amount),
            "invoice_date": date(2026, *billed), "due_date": date(2026, *due),
            "paid_date": date(2026, *paid) if paid else None,
            "open_amount": float(still_open if still_open is not None else (0 if paid else amount))}


def parts(b):
    return b["sales_volume"] + sum(c["days"] for c in b["customers"])


class TestAddsUp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = load(ROOT / "data")
        cls.a = engine.analyze(cls.ds, "TEST")
        cls.dates = [date.fromisoformat(t["period_end"]) for t in cls.a["trend"]]

    def test_parts_equal_total_change_for_every_pair_of_months(self):
        pairs = list(combinations(self.dates, 2))
        self.assertEqual(len(pairs), 15)
        for start, end in pairs:
            with self.subTest(start=start, end=end):
                b = bridge.split_change(self.ds.invoices, start, end)
                self.assertAlmostEqual(parts(b), b["change"], places=9)
                self.assertAlmostEqual(b["opening_dso"] + b["change"], b["closing_dso"], places=9)

    def test_past_due_and_not_yet_due_equal_each_customers_total(self):
        for start, end in combinations(self.dates, 2):
            for c in bridge.split_change(self.ds.invoices, start, end)["customers"]:
                self.assertAlmostEqual(c["days_past_due_ar"] + c["days_not_yet_due_ar"], c["days"], places=9)

    def test_saved_figures_add_up_including_the_rounding_line(self):
        for b in self.a["bridges"]:
            self.assertAlmostEqual(parts(b) + b["rounding"], b["change"], places=6)
            self.assertLessEqual(abs(b["rounding"]), 0.11)     # 22 rounded lines x 0.005

    def test_opening_and_closing_dso_match_the_trend(self):
        trend = {t["period_end"]: t["dso"] for t in self.a["trend"]}
        self.assertEqual([b["period_start"] for b in self.a["bridges"]], ["2026-09-30", "2026-05-31"])
        for b in self.a["bridges"]:
            self.assertAlmostEqual(b["opening_dso"], trend[b["period_start"]], delta=0.056)
            self.assertAlmostEqual(b["closing_dso"], trend[b["period_end"]], delta=0.056)

    def test_customer_balances_tie_to_the_aging_file(self):
        with open(ROOT / "data/ar_aging.csv") as f:
            rows = list(csv.DictReader(f))
        for c in self.a["bridges"][0]["customers"]:
            owed = sum(float(r["open_amount"]) for r in rows if r["customer_id"] == c["customer_id"])
            self.assertAlmostEqual(c["closing_ar"], owed, places=2)

    def test_every_customer_is_listed_largest_increase_first(self):
        for b in self.a["bridges"]:
            self.assertEqual({c["customer_id"] for c in b["customers"]}, set(self.ds.customers))
            days = [c["days"] for c in b["customers"]]
            self.assertEqual(days, sorted(days, reverse=True))


class TestBlamesTheRightThing(unittest.TestCase):
    def test_worked_example(self):
        b = bridge.split_change([
            inv("A", 900, (6, 1), (7, 1), paid=(8, 1)),
            inv("A", 600, (9, 1), (9, 15)),               # past due at the end
            inv("B", 1200, (9, 10), (10, 10)),            # not due yet at the end
        ], START, END)
        self.assertAlmostEqual(b["opening_dso"], 90)       # 900 / 900 x 90
        self.assertAlmostEqual(b["closing_dso"], 90)       # 1,800 / 1,800 x 90
        self.assertAlmostEqual(b["sales_volume"], -45)     # 900 / 1,800 x 90 - 90
        a, bb = b["customers"]
        self.assertAlmostEqual(a["days"], -15)             # (600 - 900) / 1,800 x 90
        self.assertAlmostEqual(a["days_past_due_ar"], 30)
        self.assertAlmostEqual(a["days_not_yet_due_ar"], -45)
        self.assertAlmostEqual(bb["days"], 60)             # 1,200 / 1,800 x 90
        self.assertAlmostEqual(bb["days_past_due_ar"], 0)

    def test_only_sales_changed(self):
        """Same AR on both dates, half the sales: all sales volume, no customer."""
        b = bridge.split_change([
            inv("A", 500, (6, 1), (7, 1)),
            inv("B", 500, (5, 1), (5, 31), paid=(6, 1)),
            inv("B", 500, (8, 1), (8, 31), paid=(9, 1)),
        ], START, END)
        self.assertAlmostEqual(b["sales_volume"], b["change"])
        self.assertAlmostEqual(b["change"], 45)
        self.assertTrue(all(abs(c["days"]) < 1e-9 for c in b["customers"]))

    def test_only_one_customer_changed(self):
        """Same sales on both dates and one unpaid invoice: all customer B."""
        invs = [inv("A", 500, (6, 1), (6, 20), paid=(6, 25)), inv("A", 500, (9, 1), (9, 20), paid=(9, 25)),
                inv("B", 500, (6, 1), (6, 20), paid=(6, 25)), inv("B", 500, (9, 1), (9, 20))]
        b = bridge.split_change(invs, START, END)
        self.assertAlmostEqual(b["sales_volume"], 0)
        days = {c["customer_id"]: c["days"] for c in b["customers"]}
        self.assertAlmostEqual(days["A"], 0)
        self.assertAlmostEqual(days["B"], b["change"])

    def test_no_sales_gives_no_bridge(self):
        self.assertIsNone(bridge.build([inv("A", 1, (9, 1), (9, 30))], START, END, {"A": "A"}))


class TestUndatedPayments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = load(ROOT / "data")
        cls.month, cls.trend = engine.analyze(cls.ds, "TEST")["bridges"]

    def test_effect_matches_a_separate_calculation(self):
        """Move the $60,000 by hand: opening AR goes up by that amount, nothing else moves."""
        u = self.month["undated_payments"]
        self.assertEqual((u["invoice_ids"], u["amount"]), (["INV-1018-202606"], 60000.0))
        opening = (self.month["opening_ar"] + 60000) / self.month["opening_sales"] * 90
        self.assertAlmostEqual(u["opening_dso_if_received_later"], opening, places=2)
        self.assertAlmostEqual(u["change_if_received_later"], self.month["closing_dso"] - opening, delta=0.011)
        self.assertEqual([c["customer_id"] for c in u["customers"]], ["C-1018"])

    def test_no_effect_when_the_invoice_was_billed_after_the_opening_date(self):
        self.assertIsNone(self.trend["undated_payments"])

    def test_sales_and_closing_ar_do_not_move(self):
        """Only the opening balance is in doubt."""
        sales = calc.sales_between(self.ds.invoices, date(2026, 8, 2), date(2026, 10, 31))
        self.assertAlmostEqual(self.month["closing_sales"], sales, places=2)


if __name__ == "__main__":
    unittest.main()
