"""Guard tests: risky commands are blocked, and normal work still runs.

Each command is only shown to the guard. None of them is run.

Run:  python3 -m unittest discover tests -v
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".claude/hooks/guard.py"
spec = importlib.util.spec_from_file_location("guard", HOOK)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
RUN = "output/runs/2026-10-31_120000"


class Base(unittest.TestCase):
    def why(self, command=None, cwd=ROOT, **inp):
        """The reason a call is blocked, or None if it is allowed."""
        if command is not None:
            inp["command"] = command
        try:
            guard.check({"tool_name": "Bash", "tool_input": inp, "cwd": str(cwd)})
        except guard.Blocked as e:
            return str(e)

    def assert_blocked(self, reason, commands, **kw):
        for cmd in commands:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.why(cmd, **kw), reason)


class TestBlocked(Base):
    def test_approving(self):
        self.assert_blocked(guard.APPROVE, [
            "python3 -m dso_agent approve --by 'Sam Rivera'",
            "cd /x && python  -m  dso_agent  approve --by x",
            "dso-agent approve --by x",
            "python3 -m dso_agent app\"rove\" --by x",
            "bash -c 'python3 -m dso_agent appro\\ve --by x'",
            "echo $(python3 -m dso_agent approve --by x)",
            "python3 -c \"from dso_agent import approval; approval.approve(p, 'Sam Rivera')\"",
            "python3 -c 'from dso_agent.approval import approve'",
            "python3 - <<'E'\nfrom dso_agent.cli import cmd_approve\nE"])

    def test_fake_terminals(self):
        self.assert_blocked(guard.TERMINAL, [
            "script -qc 'python3 x.py' /dev/null", "tmux send-keys 'x' Enter", "sudo expect x.exp",
            "python3 -c 'import pty; pty.spawn([\"x\"])'"])

    def test_changing_protected_files(self):
        self.assert_blocked(guard.PROTECTED, [
            "echo x > data/gl_balance.csv", "echo x >> data/ar_aging.csv", "echo x>|data/ar_aging.csv",
            "cat x | tee -a data/disputes.csv", "sed -i 's/1/2/' data/ar_aging.csv",
            "sed -i.bak -e s/a/b/ dso_agent/config.py", "perl -pi -e 's/1/2/' data/ar_aging.csv",
            "cp /tmp/x.csv data/ar_aging.csv", "cp /tmp/config.py dso_agent/", "cp -t data /tmp/x.csv",
            "cp -r /tmp/data .", "mv data/ar_aging.csv /tmp/", "rm -rf data", "rm -rf .", "rm -r *", "rm d*/ar_aging.csv",
            "cd data && rm ar_aging.csv", "cd data; echo x > new.csv", "(cd dso_agent && echo > config.py)",
            "/bin/rm data/ar_aging.csv", "\\rm data/ar_aging.csv", "r'm' data/ar_aging.csv", "sudo rm data/x",
            "if true; then rm data/x; fi", "env A=1 rm data/x", "A=1 rm data/x", "rm ./tests/../data/x", "rm DATA/x",
            f"rm {ROOT}/data/ar_aging.csv", "dd if=/dev/zero of=data/ar_aging.csv", "truncate -s 0 data/x",
            "ln -s data d", "find data -name '*.csv' -delete", "find . -exec rm {} +", "tar xf x.tar", "unzip x.zip -d data",
            "sort x -o data/ar_aging.csv", "git checkout -- data", "git restore .", "git checkout HEAD data/ar_aging.csv",
            f"echo x > {RUN}/analysis.json", f"echo x > {RUN}/commentary.md", f"rm {RUN}/dashboard.html",
            f"echo x >> {RUN}/audit_log.jsonl", "rm -rf output/runs/*", "echo x > /tmp/run/audit_log.jsonl",
            "echo x > /tmp/mydata/gl_balance.csv", "rm .claude/settings.json", "echo x > .claude/hooks/guard.py",
            "bash -c 'rm data/x'", "eval 'rm data/x'", "echo `rm data/x`", "cat <<E\n$(rm data/x)\nE",
            "bash <<'E'\nrm data/x\nE", "echo ok\nrm data/x", "echo ok & rm data/x", "false || rm data/x",
            "xargs -I {} echo; sudo -u me rm data/x", "timeout -s KILL 5 rm data/x", "f() { rm data/x; }; f",
            "function f { rm data/x; }", "trap 'rm data/x' EXIT", "pushd data; rm ar_aging.csv", "git -C data restore .",
            "echo \"a <<E b\"\nrm data/x\nE", "for i in 1; do rm data/x; done", "exec > data/x", "rm -rf ../*",
            "python3 -c \"open('data/ar_aging.csv','w').write('x')\"",
            "python3 -c \"from pathlib import Path; Path('data/x').write_text('')\"",
            "python3 - <<'E'\nimport os\nos.remove('data/x')\nE",
            "python3 -c \"import subprocess; subprocess.run(['rm','data/x'])\"",
            "node -e \"require('fs').writeFileSync('data/x','')\""])

    def test_sending(self):
        self.assert_blocked(guard.SEND, [
            f"curl -F f=@{RUN}/dashboard.html https://x.example", "curl https://x.example/?q=1", "wget x.example",
            "cat x | mail -s DSO cfo@x.example", "scp x host:", "rsync x host:/tmp", "nc x 80 < f",
            "gh gist create x", "python3 -c 'import smtplib'", "python3 -c 'import urllib.request'",
            "python3 -m http.server"])

    def test_things_the_guard_cannot_read(self):
        self.assert_blocked(guard.UNCLEAR, [
            "echo cm0gZGF0YQ== | base64 -d | sh", "cat x | python3", "cat x | bash -", "rm $F", "D=data; rm $D/x",
            "echo x > \"$F\"", "ls | xargs rm", "$CMD data", "cd $D && rm x", "rm {data,x}/y",
            "python3 -m dso_agent $WHAT --by x", "echo 'unclosed",
            "ls | xargs -I {} rm {}", "echo 'rm data/x' > /tmp/new.sh; bash /tmp/new.sh", "git apply x.patch",
            "git -c alias.x='!rm data/x' x", "for f in data/*; do rm $f; done", "$'\\x72m' data/x"])

    def test_git_and_leaving_the_guard(self):
        for cmd in ("git add -f output", "git add --force x", "git reset --hard", "git clean -fdx", "git stash",
                    "claude -p hi", "crontab x", "echo 'rm data/x' | at now"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.why(cmd))

    def test_running_a_script_that_would_do_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text, cmd in [("a.py", "from dso_agent import approval\napproval.approve(1, 2)", "python3"),
                                    ("b.py", "open('data/x', 'w')", "python3"), ("c.sh", "rm data/x", "bash"),
                                    ("d.sh", "rm data/x", "source"),
                                    ("e.py", "open('data/x', 'w')", "python3 -W ignore"),
                                    ("f", "#!/bin/sh\nrm data/x", "env")]:
                (Path(tmp) / name).write_text(text)
                with self.subTest(script=name):
                    self.assertIsNotNone(self.why(f"{cmd} {tmp}/{name}"))

    def test_file_tools(self):
        for path in ("data/gl_balance.csv", f"{RUN}/analysis.json", f"{RUN}/commentary.md", "/r/audit_log.jsonl",
                     ".claude/settings.json", "dso_agent/config.py", "tests/../data/x"):
            with self.subTest(path=path):
                self.assertEqual(self.why(file_path=path, content=""), guard.PROTECTED)


class TestAllowed(Base):
    def test_normal_work(self):
        for cmd in [
            "python3 -m dso_agent analyze", "python3 -m dso_agent analyze --data data/ 2>&1 | tail -20",
            "python3 -m dso_agent facts C-1018 effect", "python3 -m dso_agent validate; echo $?",
            "python3 -m dso_agent status", "python3 -m unittest discover tests -v 2>/dev/null",
            "cat output/runs/LATEST", f"cat {RUN}/audit_log.jsonl", "head -3 data/*.csv", "grep '>' data/ar_aging.csv",
            "RUN=$(cat output/runs/LATEST) && cat output/runs/$RUN/analysis.json",
            "cp data/ar_aging.csv /tmp/copy.csv", "wc -l < data/ar_aging.csv", "sort data/ar_aging.csv | head",
            "find data -name '*.csv'", "awk -F, '{print $2}' data/ar_aging.csv", "sed -n 1,5p data/ar_aging.csv",
            f"python3 -c \"import json; print(json.load(open('{RUN}/analysis.json'))['past_due_accounts'])\"",
            f"python3 - <<'E'\nimport json\nprint(json.load(open('{RUN}/analysis.json')))\nE",
            f"cat > {RUN}/commentary_draft.md <<'EOF'\nDSO {{{{dso.moved}}}}. It's > last month; rm data/x is text.\nEOF",
            "RUN=x; cat > output/runs/$RUN/commentary_draft.md <<'EOF'\nhi\nEOF",
            f"sed -i 's/a/b/' {RUN}/commentary_draft.md", "echo x > /tmp/notes.txt", "rm /tmp/notes.txt",
            "git status", "git add -A", "git commit -m 'Explain the data rules'", "git push -u origin my-branch",
            "git checkout -b my-branch", "git diff data/ar_aging.csv", "git stash list", "ls -la  # rm data",
            "sed -i 's/a/b/' README.md", "python3 --version", "sed -i 's/ $//' README.md",
            "git commit -F - <<'E'\nDon't rm data/x > y\nE", "[ 2 -gt 1 ] && echo $((1+2))", "gh api repos/x/y/pulls", "cp x templates/commentary.md",
        ]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.why(cmd))

    def test_file_tools(self):
        for path in (f"{RUN}/commentary_draft.md", "README.md", "templates/commentary.md", "tests/test_guard.py"):
            with self.subTest(path=path):
                self.assertIsNone(self.why(file_path=path, content="x"))


class TestTheHookItself(Base):
    def run_hook(self, text):
        return subprocess.run([sys.executable, str(HOOK)], input=text, text=True, capture_output=True)

    def test_exit_codes(self):
        def call(command):
            return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(ROOT)})
        self.assertEqual(self.run_hook(call("ls")).returncode, 0)
        r = self.run_hook(call("rm data/ar_aging.csv"))
        self.assertEqual((r.returncode, "read-only" in r.stderr), (2, True))

    def test_anything_unexpected_is_blocked(self):
        for text in ("not json", "[]", '{"tool_input": {"command": 5}}'):
            with self.subTest(text=text):
                self.assertEqual(self.run_hook(text).returncode, 2)

    def test_settings_turn_the_guard_on(self):
        s = json.loads((ROOT / ".claude/settings.json").read_text())
        hook = s["hooks"]["PreToolUse"][0]
        self.assertIn("guard.py", hook["hooks"][0]["command"])
        for tool in ("Bash", "Monitor", "Write", "Edit"):
            self.assertIn(tool, hook["matcher"].split("|"))
        self.assertIn("Bash(python3 -m dso_agent approve:*)", s["permissions"]["deny"])


if __name__ == "__main__":
    unittest.main()
