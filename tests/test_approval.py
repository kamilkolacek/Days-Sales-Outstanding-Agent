"""Approval tests: only a person can approve, and any change cancels it.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from dso_agent import approval, audit, cli, config

ROOT = Path(__file__).resolve().parent.parent
DRAFT = (ROOT / "tests/fixtures/commentary_draft.md").read_text(encoding="utf-8")
WHO = "Sam Rivera"  # a made-up approver, so no test approves in a real person's name


class Base(unittest.TestCase):
    """Each test gets its own checked run in a temporary folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        listed = mock.patch.object(config, "APPROVERS", {WHO: "controller"})
        listed.start()
        self.addCleanup(listed.stop)
        self.out = tmp.name
        self.cli("analyze", "--data", str(ROOT / "data"))
        runs = Path(self.out) / "runs"
        self.run_dir = runs / (runs / "LATEST").read_text()
        self.write("commentary_draft.md", DRAFT.replace("run_id: TEST", f"run_id: {self.run_dir.name}"))
        self.cli("validate")

    def cli(self, *args, typed=None):
        """Run a command. With `typed`, act as a person at a keyboard."""
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["dso_agent", *args, "--out", self.out]), \
                mock.patch.object(sys.stdin, "isatty", return_value=typed is not None, create=True), \
                mock.patch("builtins.input", return_value=typed), contextlib.redirect_stdout(out):
            try:
                cli.main()
            except SystemExit as e:
                out.write(str(e.code))
        return out.getvalue()

    def read(self, name):
        return (self.run_dir / name).read_text(encoding="utf-8")

    def write(self, name, text):
        (self.run_dir / name).write_text(text, encoding="utf-8")

    def state(self):
        return approval.status(self.run_dir)[0]


class TestApprove(Base):
    def test_a_person_can_approve_and_the_dashboard_says_so(self):
        self.assertEqual(self.state(), "NOT_APPROVED")
        self.assertIn("Not yet approved", self.read("dashboard.html"))
        said = self.cli("approve", "--by", WHO, typed=self.run_dir.name)
        self.assertIn("Approved by Sam Rivera", said)
        self.assertIn(audit.head_hash(self.run_dir), said)
        self.assertEqual(self.state(), "APPROVED")
        self.assertIn("Approved by Sam Rivera (controller) on", self.read("dashboard.html"))
        self.assertNotIn("Not yet approved", self.read("dashboard.html"))
        entry = audit.events(self.run_dir)[-1]
        self.assertEqual((entry["event"], entry["details"]["by"]), ("approved", WHO))
        self.assertTrue(entry["details"]["at"] and entry["actor"])
        self.assertIn("APPROVED", self.cli("status"))

    def test_refused_without_a_person_a_listed_name_or_the_run_id(self):
        for by, typed, message in [(WHO, None, "interactive terminal"),
                                   ("Claude", self.run_dir.name, "not an authorized approver"),
                                   (WHO, "yes", "Not approved")]:
            with self.subTest(message=message):
                self.assertIn(message, self.cli("approve", "--by", by, typed=typed))
                self.assertEqual(self.state(), "NOT_APPROVED")

    def test_real_command_refuses_when_no_terminal_is_attached(self):
        r = subprocess.run([sys.executable, "-m", "dso_agent", "approve", "--by", WHO, "--out", self.out],
                           cwd=ROOT, input=self.run_dir.name, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Claude can't approve its own work", r.stderr)

    def test_only_a_checked_run_can_be_approved(self):
        original = {f: self.read(f) for f in (*approval.FILES, "commentary_draft.md")}
        for name, old, new, message in [
            ("analysis.json", "2939942.04", "2939942.05", "analysis.json was edited"),
            ("commentary.md", "74.4 days", "64.4 days", "Run validate first"),
            ("dashboard.html", "74.4", "64.4", "Run validate first"),
            ("commentary_draft.md", "Collections are weakening", "Collections are fine", "Run validate first"),
        ]:
            with self.subTest(file=name):
                self.assertIn(old, original[name])
                self.write(name, original[name].replace(old, new, 1))
                with self.assertRaisesRegex(ValueError, message):
                    approval.approve(self.run_dir, WHO)
                self.write(name, original[name])
        approval.approve(self.run_dir, WHO)

    def test_cannot_approve_twice(self):
        approval.approve(self.run_dir, WHO)
        with self.assertRaisesRegex(ValueError, "already approved"):
            approval.approve(self.run_dir, WHO)


class TestChangesCancel(Base):
    def setUp(self):
        super().setUp()
        approval.approve(self.run_dir, WHO)

    def test_editing_any_approved_file_cancels(self):
        for name in approval.FILES:
            with self.subTest(file=name):
                before = self.read(name)
                self.write(name, before.replace("74.4", "64.4", 1) if "74.4" in before else before + " ")
                self.assertEqual(self.state(), "CHANGED")
                said = self.cli("status")
                self.assertIn("CANCELLED", said)
                self.assertIn(name, said)
                self.assertIn("Not yet approved", self.read("dashboard.html"))
                # putting the old text back does not bring the approval back
                self.write(name, before)
                self.assertEqual(self.state(), "CANCELLED")
                self.write("commentary.md", self.read("commentary.md"))
                self.cli("validate")
                approval.approve(self.run_dir, WHO)

    def test_deleting_an_approved_file_cancels(self):
        (self.run_dir / "commentary.md").unlink()
        self.assertIn("CANCELLED", self.cli("status"))

    def test_new_commentary_cancels(self):
        self.write("commentary_draft.md", self.read("commentary_draft.md").replace(
            "Collections are weakening", "Collections got worse"))
        self.assertIn("APPROVAL CANCELLED", self.cli("validate"))
        self.assertEqual(self.state(), "CANCELLED")
        self.assertIn("Not yet approved", self.read("dashboard.html"))
        approval.approve(self.run_dir, WHO)
        self.assertEqual(self.state(), "APPROVED")

    def test_a_failing_draft_cancels(self):
        self.write("commentary_draft.md", self.read("commentary_draft.md").replace("{{dso}}", "80 days"))
        said = self.cli("validate")
        self.assertIn("APPROVAL CANCELLED", said)
        self.assertIn("FAIL", said)
        self.assertEqual(self.state(), "CANCELLED")

    def test_checking_again_without_changes_keeps_the_approval(self):
        page = self.read("dashboard.html")
        self.assertIn("still approved by Sam Rivera", self.cli("validate"))
        self.assertEqual((self.state(), self.read("dashboard.html")), ("APPROVED", page))

    def test_a_new_run_starts_unapproved(self):
        with mock.patch("dso_agent.cli.datetime") as clock:
            clock.now.return_value.strftime.return_value = "999999"
            self.cli("analyze", "--data", str(ROOT / "data"))
        self.assertIn("NOT APPROVED", self.cli("status"))

    def test_an_edited_log_is_not_trusted(self):
        log = self.read("audit_log.jsonl")
        for text in (log.replace(WHO, "Someone Else"), log.split("\n", 1)[1], "not json\n"):
            with self.subTest(start=text[:20]):
                self.write("audit_log.jsonl", text)
                self.assertEqual(self.state(), "LOG_BROKEN")
                self.assertIn("LOG BROKEN", self.cli("status"))
                self.assertIn("Not yet approved", self.read("dashboard.html"))
                with self.assertRaisesRegex(ValueError, "can't be trusted"):
                    approval.approve(self.run_dir, WHO)


class TestGuard(unittest.TestCase):
    def blocked(self, tool, **inp):
        r = subprocess.run([sys.executable, str(ROOT / ".claude/hooks/guard.py")], text=True,
                           input=json.dumps({"tool_name": tool, "tool_input": inp}), capture_output=True)
        return r.returncode == 2

    def test_claude_cannot_approve_by_any_route(self):
        for cmd in ["python3 -m dso_agent approve --by 'Sam Rivera'",
                    "cd /x && python  -m  dso_agent  approve --by x",
                    "dso-agent approve --by x",
                    "python3 -c \"from dso_agent import approval; approval.approve(p, 'Sam Rivera')\"",
                    "python3 -c 'from dso_agent.approval import approve'",
                    "script -qc 'python3 x.py' /dev/null",
                    "python3 -c 'import pty; pty.spawn([\"x\"])'",
                    "echo '{}' >> output/runs/x/audit_log.jsonl",
                    "python3 -c \"open('output/runs/x/audit_log.jsonl','w')\""]:
            with self.subTest(cmd=cmd):
                self.assertTrue(self.blocked("Bash", command=cmd))
        self.assertTrue(self.blocked("Write", file_path="/r/output/runs/x/audit_log.jsonl", content=""))

    def test_normal_work_is_allowed(self):
        for cmd in ["python3 -m dso_agent analyze", "python3 -m dso_agent validate",
                    "python3 -m dso_agent status", "python3 -m unittest discover tests -v",
                    "cat output/runs/x/audit_log.jsonl", "git add dso_agent/approval.py"]:
            with self.subTest(cmd=cmd):
                self.assertFalse(self.blocked("Bash", command=cmd))
        self.assertFalse(self.blocked("Write", file_path="/r/output/runs/x/commentary_draft.md", content="x"))

    def test_settings_turn_the_guard_on(self):
        s = json.loads((ROOT / ".claude/settings.json").read_text())
        self.assertIn("guard.py", json.dumps(s["hooks"]))
        self.assertIn("Bash(python3 -m dso_agent approve:*)", s["permissions"]["deny"])


if __name__ == "__main__":
    unittest.main()
