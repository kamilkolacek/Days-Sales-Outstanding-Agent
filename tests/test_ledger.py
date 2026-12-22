"""General ledger tests: any difference is found, shown and disclosed.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from dso_agent import commentary, dashboard, engine, facts
from dso_agent.data import DataError, load
from tests.test_approval import Base as ApprovalBase, WHO

ROOT = Path(__file__).resolve().parent.parent
DRAFT = (ROOT / "tests/fixtures/commentary_draft.md").read_text(encoding="utf-8")
HEAD = "as_of_date,gl_account,gl_balance,currency\n"
SENTENCE = "- The general ledger balance {{ledger.compared}} total AR.\n"


class Base(unittest.TestCase):
    def analyze(self, rows: str | None):
        """Analyze the sample data with this ledger file, or with none."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            shutil.copytree(ROOT / "data", data)
            (data / "gl_balance.csv").unlink()
            if rows is not None:
                (data / "gl_balance.csv").write_text(HEAD + rows, encoding="utf-8")
            return engine.analyze(load(data), "TEST")

    def total(self):
        return self.analyze(None)["portfolio"]["total_ar"]


class TestComparison(Base):
    def test_the_sample_data_matches(self):
        a = engine.analyze(load(ROOT / "data"), "TEST")
        self.assertEqual((a["ledger"]["status"], a["ledger"]["difference"]), ("MATCHES", 0))
        self.assertIn("gl_balance.csv", a["input_hashes"])

    def test_one_cent_is_a_difference_in_either_direction(self):
        for cents, said in ((0.01, "is $0.01 higher than"), (-0.01, "is $0.01 lower than")):
            with self.subTest(cents=cents):
                a = self.analyze(f"2026-10-31,1200,{self.total() + cents:.2f},USD\n")
                self.assertEqual((a["ledger"]["status"], a["ledger"]["difference"]), ("DIFFERS", cents))
                self.assertEqual(facts.build(a)["ledger.compared"], said)

    def test_several_ledger_accounts_are_added_up(self):
        a = self.analyze(f"2026-10-31,1200,{self.total() + 500:.2f},USD\n2026-10-31,1290,-500.00,USD\n")
        self.assertEqual(a["ledger"]["status"], "MATCHES")

    def test_no_file_means_not_checked_and_never_a_match(self):
        a = self.analyze(None)
        self.assertEqual(a["ledger"]["status"], "NOT_ENTERED")
        self.assertIn("not been checked against the general ledger", dashboard.render(a))
        a.pop("ledger")                                  # a run made before this check existed
        self.assertIn("not been checked against the general ledger", dashboard.render(a))

    def test_the_ledger_never_changes_the_metrics(self):
        a, b = self.analyze(None), self.analyze("2026-10-31,1200,1.00,USD\n")
        for k in ("portfolio", "trend", "bridges", "past_due_accounts"):
            self.assertEqual(a[k], b[k])


class TestBadLedgerFiles(Base):
    def test_rejected_with_a_clear_message(self):
        for rows, message in [("2026-09-30,1200,100.00,USD\n", "for the same date"),
                              ("2026-10-31,1200,lots,USD\n", "non-numeric gl_balance"),
                              ("2026-10-31,1200,,USD\n", "non-numeric gl_balance"),
                              ("2026-10-31,,100.00,USD\n", "no gl_account"),
                              ("2026-10-31,1200,1.00,USD\n2026-10-31,1200,1.00,USD\n", "twice"),
                              ("2026-10-31,1200,100.00,EUR\n", "mixed currencies"),
                              ("", "has no rows")]:
            with self.subTest(message=message), self.assertRaisesRegex(DataError, message):
                self.analyze(rows)


class TestDisclosure(Base):
    def test_commentary_must_disclose_a_difference_or_a_missing_check(self):
        for rows, said in [("2026-10-31,1200,3000000.00,USD\n", "higher than total AR"), (None, "was not entered")]:
            with self.subTest(said=said):
                a = self.analyze(rows)
                self.assertTrue(any(e.startswith("K5") and "ledger" in e for e in commentary.check(DRAFT, a)))
                draft = DRAFT.rstrip() + "\n" + SENTENCE
                self.assertEqual(commentary.check(draft, a), [])
                self.assertIn(said, commentary.fill(draft, a))

    def test_dashboard_shows_the_difference(self):
        page = dashboard.render(self.analyze(f"2026-10-31,1200,{self.total() - 12500:.2f},USD\n"))
        self.assertIn("does not match the general ledger: $12,500.00 difference", page)
        self.assertIn("so the ledger is lower", page)


class TestApproverSeesIt(ApprovalBase):
    def test_shown_before_the_person_confirms(self):
        self.assertIn("GENERAL LEDGER: Total AR matches the general ledger",
                      self.cli("approve", "--by", WHO, typed="no"))


if __name__ == "__main__":
    unittest.main()
