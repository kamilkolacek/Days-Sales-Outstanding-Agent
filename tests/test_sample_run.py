"""Step 5 tests: the published sample run and the README stay true.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from dso_agent import commentary, dashboard, engine
from dso_agent.data import load

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples/sample-run"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class TestSampleRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads(read(SAMPLE / "analysis.json"))
        cls.draft = read(SAMPLE / "commentary_draft.md")

    def test_todays_code_gives_the_same_numbers(self):
        fresh = json.loads(json.dumps(engine.analyze(load(ROOT / "data"), self.saved["run_id"])))
        for a in (fresh, dict(self.saved)):
            a.pop("generated_at", None)
        self.assertEqual(fresh, {k: v for k, v in self.saved.items() if k != "generated_at"})

    def test_commentary_passes_and_matches_its_draft(self):
        self.assertEqual(commentary.check(self.draft, self.saved), [])
        self.assertEqual(commentary.fill(self.draft, self.saved), read(SAMPLE / "commentary.md"))

    def test_dashboard_matches(self):
        self.assertEqual(dashboard.render(self.saved, read(SAMPLE / "commentary.md")),
                         read(SAMPLE / "dashboard.html"))


class TestDocs(unittest.TestCase):
    def test_links_to_files_work(self):
        for doc in ("README.md", "INSTRUCTIONS.md", "HUMAN_IN_THE_LOOP.md", "CHANGELOG.md"):
            for link in re.findall(r"\]\((?!https?:)([^)#]+)", read(ROOT / doc)):
                with self.subTest(doc=doc, link=link):
                    self.assertTrue((ROOT / link).exists())

    def test_readme_headline_numbers_match_the_sample_run(self):
        p = json.loads(read(SAMPLE / "analysis.json"))["portfolio"]
        self.assertIn(f"DSO {p['dso']} | best possible {p['best_possible_dso']} | average days delinquent "
                      f"{p['average_days_delinquent']}", read(ROOT / "README.md"))


if __name__ == "__main__":
    unittest.main()
