"""Step 3 tests: every number on the dashboard ties to the analysis.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import copy
import re
import unittest
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from dso_agent import bridge, dashboard, engine
from dso_agent.data import load

ROOT = Path(__file__).resolve().parent.parent


class Text(HTMLParser):
    """Collect what a reader sees, plus tooltips. Skips styles, scripts and axis ticks."""

    def __init__(self, page):
        super().__init__()
        self.parts, self.skip = [], None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("style", "script") or attrs.get("class") == "tick":
            self.skip = tag
        self.parts.append(attrs.get("data-tip", ""))

    def handle_endtag(self, tag):
        if tag == self.skip:
            self.skip = None

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def leaves(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from leaves(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from leaves(v)
    elif x is not None and not isinstance(x, bool):
        yield x


def untied_numbers(page: str, a: dict) -> list[str]:
    """Numbers shown on the page that are not in the analysis."""
    allowed = set()
    for v in leaves(a):
        if isinstance(v, str):                       # labels, such as "Other 15 customers"
            allowed.update(re.findall(r"\d+", v))
        else:
            v = abs(v)
            allowed.update({f"{v:.1f}", f"{v:.2f}", f"{v * 100:.0f}%", f"{v:.1f}%"})
            if v == int(v):
                allowed.add(str(int(v)))
            allowed.add(f"${v:,.2f}")                # ledger amounts are shown to the cent
            if v >= 1:
                allowed.add(f"${v:,.0f}")
    text = " ".join(Text(page).parts).replace(a["run_id"], "")
    text = re.sub(r"[A-Z][a-z]{2} \d{1,2}, \d{4}", "", text)     # dates have their own test
    return [n for n in re.findall(r"\$?\d[\d,]*(?:\.\d+)?%?", text) if n.rstrip(",") not in allowed]


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = load(ROOT / "data")
        cls.a = engine.analyze(cls.ds, "TEST")
        cls.page = dashboard.render(cls.a)
        cls.text = " ".join(" ".join(Text(cls.page).parts).split())


class TestNumbersTie(Base):
    def test_every_number_on_the_page_is_in_the_analysis(self):
        self.assertEqual(untied_numbers(self.page, self.a), [])

    def test_the_check_above_catches_a_wrong_number(self):
        for right, wrong in [("74.4", "74.9"), ("+3.61", "+3.62"), ("$499,709", "$499,708"),
                             ("64.6%", "65.6%")]:
            with self.subTest(wrong=wrong):
                self.assertIn(right, self.page)
                self.assertEqual(len(untied_numbers(self.page.replace(right, wrong, 1), self.a)), 1)

    def test_headlines_show_the_right_metric(self):
        for label, value in [("DSO", "74.4"), ("Best Possible DSO", "32.5"),
                             ("Average Days Delinquent", "41.9"), ("Collection Effectiveness", "64.6%")]:
            self.assertIn(f"<div class='label'>{label}</div><div class='value'>{value}</div>", self.page)

    def test_figures_sit_beside_the_right_name(self):
        """Every number tying is not enough if it is printed on the wrong row."""
        for b in self.a["bridges"]:
            for r in b["steps"]:
                self.assertRegex(self.page, f"<span class='name'>{r['label']}</span>(?:(?!class='name').)*<span class='amount'>"
                                            f"{re.escape(dashboard._signed(r['days']))}</span>")
        top = self.a["past_due_accounts"][0]
        cells = [f"${top['past_due']:,.0f}", f"{top['dso_days']:.2f}",
                 dashboard._signed(top["dso_change_since_last_month"]),
                 f"{top['oldest_days_past_due']} days late", "None", top["account_owner"]]
        self.assertIn(f"<th scope='row'>{top['customer_name']}</th>"
                      + "".join(f"<td>{c}</td>" for c in cells), self.page)

    def test_dates(self):
        found = set(re.findall(r"[A-Z][a-z]{2} \d{1,2}, \d{4}", self.text))
        self.assertEqual(found, {dashboard._day(t["period_end"]) for t in self.a["trend"]})

    def test_change_since_last_month_equals_the_shown_figures(self):
        now, before = self.a["trend"][-1], self.a["trend"][-2]
        for k, v in self.a["change_since_last_month"].items():
            if k != "since":
                self.assertAlmostEqual(before[k] + v, now[k], places=6)


class TestBridgeSteps(Base):
    def test_steps_run_from_zero_to_the_total_without_gaps(self):
        for b in self.a["bridges"]:
            s = b["steps"]
            self.assertEqual(s[0]["from"], 0)
            self.assertAlmostEqual(s[-1]["to"], b["change"], places=6)
            self.assertAlmostEqual(sum(r["days"] for r in s), b["change"], places=6)
            for one, two in zip(s, s[1:]):
                self.assertEqual(one["to"], two["from"])

    def test_named_customers_are_the_biggest_movers_in_either_direction(self):
        b = {"change": -4.0, "sales_volume": 1.0, "customers": [
            {"customer_id": n, "customer_name": n, "days": d, "days_past_due_ar": 0, "days_not_yet_due_ar": 0}
            for n, d in (("A", 2.0), ("B", 0.5), ("C", -7.5))]}
        self.assertEqual([(r["label"], r["days"], r["to"]) for r in bridge.steps(b, 2)],
                         [("Sales volume", 1.0, 1.0), ("A", 2.0, 3.0), ("C", -7.5, -4.5),
                          ("Other 1 customers", 0.5, -4.0)])

    def test_a_falling_dso_still_draws_inside_the_chart(self):
        a = copy.deepcopy(self.a)
        for r in a["bridges"][0]["steps"]:
            r["days"], r["from"], r["to"] = -r["days"], -r["from"], -r["to"]
        a["bridges"][0]["change"] *= -1
        for left, width in re.findall(r"left:([\d.-]+)%;width:([\d.-]+)%'></i>", dashboard.render(a)):
            self.assertGreaterEqual(float(left), 0)
            self.assertLessEqual(float(left) + float(width), 100.02)


class TestAccounts(Base):
    def test_all_accounts_tie_to_past_due_ar_and_delinquent_days(self):
        rows = self.a["past_due_accounts"]
        self.assertAlmostEqual(sum(r["past_due"] for r in rows), self.a["portfolio"]["past_due"], places=2)
        self.assertAlmostEqual(sum(r["dso_days"] for r in rows),
                               self.a["portfolio"]["average_days_delinquent"], delta=0.15)

    def test_ranked_by_past_due_balance_and_five_shown(self):
        rows = self.a["past_due_accounts"]
        self.assertEqual(rows, sorted(rows, key=lambda r: -r["past_due"]))
        section = self.page.split("Accounts to act on")[1]
        self.assertEqual(section.count("<th scope='row'>"), 5)

    def test_disputed_balance_is_flagged(self):
        summit = next(r for r in self.a["past_due_accounts"] if r["customer_id"] == "C-1006")
        self.assertEqual(summit["past_due_in_dispute"], summit["past_due"])


class TestPageIsSafe(Base):
    def test_loads_nothing_from_the_internet(self):
        self.assertNotRegex(self.page, r"https?://|<link|<img|@import|fetch\(|src=")

    def test_customer_names_cannot_inject_code(self):
        ds = load(ROOT / "data")
        ds.customers["C-1018"]["customer_name"] = "<script>alert(1)</script>\" onfocus='x"
        page = dashboard.render(engine.analyze(ds, "TEST"))
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("\" onfocus='x", page)

    def test_missing_values_show_as_not_available(self):
        """A quiet period has no DSO. The page must say so rather than fail or show 0."""
        ds = load(ROOT / "data")
        ds.history = []
        ds.open_invoices = [i for i in ds.open_invoices if i["invoice_date"] < date(2026, 7, 1)]
        page = dashboard.render(engine.analyze(ds, "TEST"))
        self.assertIn("n/a", page)
        self.assertIn("a period has no sales", page)


if __name__ == "__main__":
    unittest.main()
