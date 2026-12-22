#!/usr/bin/env python3
"""Claude Code PreToolUse guard for the DSO agent.

Runs before every Bash / Write / Edit call Claude makes in this repo and blocks
anything that would let the agent act as the approver:

  * approving a run, by the command line, by Python code or through a fake terminal
  * changing an audit log

Permission rules in settings.json match how a command starts. This hook reads the
whole command, so rewording it does not get around the rule.

Protocol: Claude Code passes the tool call as JSON on stdin. Exit code 2 blocks the
call and shows stderr to Claude. Exit 0 allows it."""
from __future__ import annotations

import json
import re
import sys

APPROVE = "approving a run is for a named person"
TERMINAL = "fake-terminal tools could get around the person-only check"
BLOCK_BASH = [
    (r"dso[-_]agent\b[^\n;&|]*\bapprove\b", APPROVE),
    (r"\bapproval\s*\.\s*(approve|audit)\b|\bimport\b[^\n;]*\bapprove\b|\bcmd_approve\b", APPROVE),
    (r"(^|[\s;&|(])(script|unbuffer|expect|socat)\s", TERMINAL),
    (r"\bpty\b|\bopenpty\b|\bforkpty\b", TERMINAL),
]
WRITE_VERBS = (r"(>|\btee\b|\bcp\b|\bmv\b|\brm\b|\bsed\s+-i|\btruncate\b|\bchmod\b|\bln\b|\btouch\b|"
               r"\bpython3?\b|\bperl\b|\bdd\b)")


def block(reason: str) -> None:
    print(f"Blocked by .claude/hooks/guard.py: {reason}. See HUMAN_IN_THE_LOOP.md. "
          "Ask the user to do this step themselves.", file=sys.stderr)
    sys.exit(2)


def check(call: dict) -> None:
    inp = call.get("tool_input") or {}
    if call.get("tool_name") == "Bash":
        cmd = inp.get("command", "")
        for pattern, reason in BLOCK_BASH:
            if re.search(pattern, cmd, re.I):
                block(reason)
        if "audit_log" in cmd and re.search(WRITE_VERBS, cmd):
            block("audit logs are read-only for the agent")
    elif re.search(r"audit_log\.jsonl$", inp.get("file_path") or inp.get("notebook_path") or ""):
        block("audit logs are read-only for the agent")


def main() -> None:
    try:
        call = json.load(sys.stdin)
    except ValueError:
        block("could not read the tool call, so it was not allowed")
    check(call)


if __name__ == "__main__":
    main()
