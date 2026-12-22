"""Step 4 tests: Claude's commentary can't carry a wrong or hand-typed number.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dso_agent import commentary, dashboard, engine, facts
from dso_agent.data import load
from tests.test_dashboard import untied_numbers

ROOT = Path(__file__).resolve().parent.parent
DRAFT = (ROOT / "tests/fixtures/commentary_draft.md").read_text(encoding="utf-8")


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = engine.analyze(load(ROOT / "data"), "TEST")
        cls.facts = facts.build(cls.a)

    def assert_caught(self, code, old, new):
        self.assertIn(old, DRAFT)
        errors = commentary.check(DRAFT.replace(old, new, 1), self.a)
        self.assertTrue(any(e.startswith(code) for e in errors), f"{new!r} gave {errors}")


class TestGoodDraft(Base):
    def test_it_passes(self):
        self.assertEqual(commentary.check(DRAFT, self.a), [])

    def test_numbers_are_filled_in_with_their_direction(self):
        text = commentary.fill(DRAFT, self.a)
        self.assertIn("DSO rose 5.3 days in the last month to 74.4 days.", text)
        self.assertIn("Horizon Sports Network added 3.61 days", text)
        self.assertIn("contests only $18,000", text)
        self.assertNotIn("{{", text)

    def test_every_number_in_the_finished_text_is_in_the_analysis(self):
        page = dashboard.render(self.a, commentary.fill(DRAFT, self.a))
        self.assertIn("<h2>Commentary</h2>", page)
        # facts write dates as "October 31, 2026" and round trend changes to 1 decimal
        for v in self.facts.values():
            if v.endswith(", 2026"):
                page = page.replace(v, "")
        page = page.replace(self.facts["dso.moved_since_trend_start"], "")
        page = page.replace(self.facts["month.undated.dso_moved"], "")
        self.assertEqual(untied_numbers(page, self.a), [])


class TestWrongNumbersAreCaught(Base):
    def test_typed_numbers(self):
        for typed in ("74.4 days", "$499,709", "56%", "74", "two weeks", "half of it", "doubled",
                      "Q3", "ten days", "a third", "five accounts"):
            with self.subTest(typed=typed):
                self.assert_caught("K3", "{{dso}}", typed)

    def test_unknown_or_broken_blanks(self):
        for bad in ("{{dso.next_month}}", "{{}}", "{{account.C-9999.past_due}}", "{{dso}", "{{dso"):
            with self.subTest(bad=bad):
                self.assert_caught("K2", "{{dso}}", bad)

    def test_a_real_number_on_the_wrong_customer(self):
        self.assert_caught("K4", "{{account.C-1003.past_due}}", "{{account.C-1018.past_due}}")

    def test_swapped_customers_in_one_sentence(self):
        a, b = "{{trend.C-1003.effect}}", "{{trend.C-1006.effect}}"
        swapped = DRAFT.replace(a, "@").replace(b, a).replace("@", b)
        self.assertEqual(sum(e.startswith("K4") for e in commentary.check(swapped, self.a)), 2)

    def test_a_customer_number_with_no_name(self):
        self.assert_caught("K4", "{{dso}}.", "{{dso}}. It {{month.C-1018.effect}}.")

    def test_a_number_inside_a_customer_name_is_fine(self):
        ds = load(ROOT / "data")
        ds.customers["C-1018"]["customer_name"] = "Studio 54 Network"
        a = engine.analyze(ds, "TEST")
        draft = DRAFT.replace("Horizon Sports Network", "Studio 54 Network")
        self.assertEqual(commentary.check(draft, a), [])


class TestNothingImportantIsLeftOut(Base):
    def test_missing_pieces(self):
        for code, old, new in [
            ("K1", "status: DRAFT", "status: APPROVED"),
            ("K1", "run_id: TEST", "run_id: 2026-09-30_000000"),
            ("K5", "## Data gaps", "## Other notes"),
            ("K5", "- **Quantum Telecom** owes", "- One customer owes"),
            ("K5", "{{account.C-1006.amount_disputed}}", "part"),
            ("K5", "{{month.undated.amount}}", "some"),
            ("K5", "{{month.undated.dso_moved}}", "moved less"),
            ("K6", "Horizon Sports Network.", "Horizon Sports Network. See https://pay.example."),
            ("K6", "Horizon Sports Network.", "Horizon Sports Network. <script>x</script>"),
        ]:
            with self.subTest(change=new):
                self.assert_caught(code, old, new)

    def test_no_header(self):
        self.assertTrue(commentary.check("DSO is up.", self.a))


class TestFactsMatchTheAnalysis(Base):
    def test_directions(self):
        self.assertEqual(self.facts["effectiveness.moved"], "fell 4.2 points")
        self.assertEqual(self.facts["month.C-1003.effect"], "removed 0.02 days")
        self.assertEqual(self.facts["month.sales_volume"], "had no measurable effect")
        self.assertEqual(self.facts["account.C-1011.oldest"], "1 day past due")

    def test_every_customer_effect_ties_to_the_bridge(self):
        for name, b in zip(("month", "trend"), self.a["bridges"]):
            for c in b["customers"]:
                said = self.facts[f"{name}.{c['customer_id']}.effect"]
                if c["days"] == 0:
                    self.assertEqual(said, "had no measurable effect")
                else:
                    verb, size, _ = said.split()
                    self.assertEqual((verb == "added", float(size)), (c["days"] > 0, abs(c["days"])))


class TestCommandLine(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "dso_agent", *args, "--out", self.tmp],
                              cwd=ROOT, capture_output=True, text=True)

    def test_validate_fills_the_dashboard_and_a_failure_removes_it(self):
        with tempfile.TemporaryDirectory() as self.tmp:
            self.run_cli("analyze")
            runs = Path(self.tmp) / "runs"
            run = runs / (runs / "LATEST").read_text()
            self.assertIn("No commentary yet", self.run_cli("validate").stderr)

            good = DRAFT.replace("run_id: TEST", f"run_id: {run.name}")
            (run / "commentary_draft.md").write_text(good, encoding="utf-8")
            r = self.run_cli("validate")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("rose 5.3 days", (run / "commentary.md").read_text())
            self.assertIn("<h2>Commentary</h2>", (run / "dashboard.html").read_text())

            (run / "commentary_draft.md").write_text(good.replace("{{dso}}", "80 days"), encoding="utf-8")
            r = self.run_cli("validate")
            self.assertEqual(r.returncode, 1)
            self.assertIn("'80' is typed by hand", r.stdout)
            self.assertFalse((run / "commentary.md").exists())
            self.assertNotIn("<h2>Commentary</h2>", (run / "dashboard.html").read_text())

    def test_agent_settings_protect_the_data_and_results(self):
        deny = json.loads((ROOT / ".claude/settings.json").read_text())["permissions"]["deny"]
        # An Edit rule covers every file-editing tool. Claude Code ignores Write rules and warns.
        self.assertFalse([r for r in deny if r.startswith("Write(")])
        for path in ("data/**", "output/runs/**/analysis.json", "output/runs/**/commentary.md"):
            self.assertIn(f"Edit({path})", deny)


if __name__ == "__main__":
    unittest.main()
