"""Row-by-row tie-out: every figure on the dashboard sits in the right place.

test_dashboard.py already checks that every number on the page appears somewhere in
analysis.json. That check passes even if two figures trade places, for example two
customers' past-due balances swapped in the accounts table, because both numbers are
still in the analysis. These tests close that gap. They read each table and headline
off the finished page and compare it, row by row and cell by cell, with the exact
analysis entry it should show, and they fail if a row is missing, extra or out of order.

The formats are written out again here on purpose, so a change to the dashboard's own
formatting can't hide a wrong figure.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import re
import unittest
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from dso_agent import dashboard, engine
from dso_agent.data import load

ROOT = Path(__file__).resolve().parent.parent
MINUS = "\u2212"


# The page's formats, written out independently.
def money(x: float) -> str:
    return f"${x:,.0f}"


def num(x: float | None, suffix: str = "") -> str:
    return "n/a" if x is None else f"{x:.1f}{suffix}"


def signed(x: float | None, places: int = 2) -> str:
    if x is None:
        return "n/a"
    sign = "+" if x > 0 else MINUS if x < 0 else ""
    return f"{sign}{abs(x):.{places}f}"


def day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def bucket_name(key: str) -> str:
    return "Not due yet" if key == "current" else f"{key} days late"


class Tables(HTMLParser):
    """Every <table> on the page as a list of rows; each row is a list of cell texts."""

    def __init__(self, page: str):
        super().__init__()
        self.tables, self._row, self._cell = [], None, None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self._row = []
        elif tag in ("th", "td") and self._row is not None:
            self._cell = ""

    def handle_endtag(self, tag):
        if tag in ("th", "td") and self._cell is not None:
            self._row.append(" ".join(self._cell.split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.tables[-1].append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell += data


class RowTieOut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = engine.analyze(load(ROOT / "data"), "TEST")
        cls.page = dashboard.render(cls.a)
        cls.tables = Tables(cls.page).tables

    def table(self, first_header: str, page: str | None = None) -> list[list[list[str]]]:
        """Data rows of every table whose first column header is `first_header`, in page order."""
        tables = Tables(page).tables if page is not None else self.tables
        return [t[1:] for t in tables if t and t[0][0] == first_header]

    # ------------------------------------------------------------ expected rows ---
    def expected_trend(self, a):
        return [[day(t["period_end"]), num(t["dso"]), num(t["best_possible_dso"]),
                 num(t["average_days_delinquent"]), num(t["collection_effectiveness_index"], "%"),
                 money(t["total_ar"])] for t in a["trend"]]

    def expected_bridge(self, b):
        rows = [["Sales volume", signed(b["sales_volume"]), "", ""]]
        rows += [[c["customer_name"], signed(c["days"]), signed(c["days_past_due_ar"]),
                  signed(c["days_not_yet_due_ar"])] for c in b["customers"]]
        if b["rounding"]:
            rows.append(["Rounding", signed(b["rounding"]), "", ""])
        rows.append(["Total change", signed(b["change"]), "", ""])
        return rows

    def expected_aging(self, a):
        p = a["portfolio"]
        return [[bucket_name(k), money(v)] for k, v in p["aging"].items()] + [["Total", money(p["total_ar"])]]

    def expected_accounts(self, a):
        rows = []
        for r in a["past_due_accounts"][:a["policy"]["TOP_ACCOUNTS"]]:
            late = r["oldest_days_past_due"]
            rows.append([r["customer_name"], money(r["past_due"]),
                         "n/a" if r["dso_days"] is None else f"{r['dso_days']:.2f}",
                         signed(r["dso_change_since_last_month"]),
                         f"{late} day{'' if late == 1 else 's'} late",
                         money(sum(d["disputed_amount"] for d in r["disputes"])) if r["disputes"] else "None",
                         r["account_owner"]])
        return rows

    # ------------------------------------------------------------------- tests ---
    def test_page_has_the_expected_tables(self):
        self.assertEqual(len(self.table("Month-end")), 1)
        self.assertEqual(len(self.table("Driver")), len(self.a["bridges"]))
        self.assertEqual(len(self.table("Age")), 1)
        self.assertEqual(len(self.table("Account")), 1)
        self.assertEqual(len(self.tables), 3 + len(self.a["bridges"]), "a table on the page is not checked here")

    def test_trend_table_rows(self):
        self.assertEqual(self.table("Month-end")[0], self.expected_trend(self.a))

    def test_bridge_table_rows(self):
        for shown, b in zip(self.table("Driver"), self.a["bridges"]):
            with self.subTest(since=b["period_start"]):
                self.assertEqual(shown, self.expected_bridge(b))

    def test_aging_table_rows(self):
        self.assertEqual(self.table("Age")[0], self.expected_aging(self.a))

    def test_aging_bars_match_their_buckets(self):
        section = self.page.split("<h2>AR aging</h2>")[1].split("</section>")[0]
        bars = re.findall(r"<span class='name'>([^<]*)</span>.*?<span class='amount'>([^<]*)</span>", section)
        self.assertEqual([list(b) for b in bars], self.expected_aging(self.a)[:-1])
        p = self.a["portfolio"]
        self.assertIn(f"{money(p['past_due'])} of {money(p['total_ar'])} is past due "
                      f"({p['pct_past_due'] * 100:.0f}%)", section)

    def test_every_account_row(self):
        self.assertEqual(self.table("Account")[0], self.expected_accounts(self.a))

    def test_headline_tiles_show_their_own_value_and_change(self):
        p, c = self.a["portfolio"], self.a["change_since_last_month"]
        for label, key, suffix, unit in [
                ("DSO", "dso", "", "days"), ("Best Possible DSO", "best_possible_dso", "", "days"),
                ("Average Days Delinquent", "average_days_delinquent", "", "days"),
                ("Collection Effectiveness", "collection_effectiveness_index", "%", "points")]:
            with self.subTest(tile=label):
                tile = self.page.split(f"<div class='label'>{label}</div>")[1].split("<div class='card")[0]
                self.assertIn(f"<div class='value'>{num(p[key], suffix)}</div>", tile)
                change = c[key]
                if change:
                    self.assertIn(f"{signed(change, 1)} {unit}</span>", tile)
                    self.assertIn(f"since {day(c['since'])}", tile)

    def test_a_swapped_pair_is_caught(self):
        """Swap two customers' past-due balances. Both numbers are still in the analysis,
        so a check that only looks for each number somewhere would pass; this one must not."""
        first, second = self.a["past_due_accounts"][:2]
        x, y = f"<td>{money(first['past_due'])}</td>", f"<td>{money(second['past_due'])}</td>"
        swapped = self.page.replace(x, "@@", 1).replace(y, x, 1).replace("@@", y, 1)
        self.assertNotEqual(swapped, self.page)
        self.assertNotEqual(self.table("Account", swapped)[0], self.expected_accounts(self.a))


if __name__ == "__main__":
    unittest.main()
