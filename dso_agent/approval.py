"""Record a person's approval of one run, and cancel it if anything changes.

An approval is not a flag that can be edited. It is an entry in the run's audit log
holding a fingerprint (SHA-256) of the three files the person approved. The run counts
as approved only while the log is intact and all three files still match."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import audit, commentary, config as C, dashboard

FILES = ("analysis.json", "commentary.md", "dashboard.html")


def _fingerprint(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _last(run_dir: Path, *events: str) -> dict | None:
    return next((e for e in reversed(audit.events(run_dir)) if e["event"] in events), None)


def record_analysis(run_dir: Path) -> None:
    """Called by `analyze`, so a later edit to the numbers can be detected."""
    audit.log(run_dir, "analyzed", analysis_sha256=_fingerprint(run_dir / "analysis.json"))


def status(run_dir: Path) -> tuple[str, dict | None, str]:
    """Return (state, approval entry, explanation). Reads only; changes nothing.

    States: NOT_APPROVED, APPROVED, CANCELLED, CHANGED (approved, but a file no
    longer matches), LOG_BROKEN (the record itself can't be trusted)."""
    ok, why = audit.verify(run_dir)
    if not ok:
        return "LOG_BROKEN", None, why
    last = _last(run_dir, "analyzed", "approved", "approval_cancelled")
    if last is None or last["event"] == "analyzed":
        return "NOT_APPROVED", None, "nobody has approved this run"
    if last["event"] == "approval_cancelled":
        return "CANCELLED", None, last["details"]["reason"]
    changed = [f for f in FILES if _fingerprint(run_dir / f) != last["details"]["sha256"][f]]
    if changed:
        return "CHANGED", last, f"{', '.join(changed)} changed after approval"
    return "APPROVED", last, f"approved by {last['details']['by']}"


def approve(run_dir: Path, by: str) -> dict:
    """Record the approval and stamp the dashboard. The command line makes sure a
    person is at the keyboard before calling this."""
    if by not in C.APPROVERS:
        raise ValueError(f"'{by}' is not an authorized approver. Approvers are listed in "
                         f"dso_agent/config.py: {', '.join(C.APPROVERS)}")
    state, _, why = status(run_dir)
    if state == "LOG_BROKEN":
        raise ValueError(f"The audit log can't be trusted ({why}). Run analyze again.")
    if state == "APPROVED":
        raise ValueError(f"This run is already {why}.")
    if state == "CHANGED":
        cancel(run_dir, why)
    if _last(run_dir, "analyzed")["details"]["analysis_sha256"] != _fingerprint(run_dir / "analysis.json"):
        raise ValueError("analysis.json was edited after Python wrote it. Run analyze again.")

    for f in ("commentary_draft.md", "commentary.md", "dashboard.html"):
        if not (run_dir / f).exists():
            raise ValueError(f"{f} is missing. Run validate first.")
    a = json.loads(_read(run_dir / "analysis.json"))
    draft, final = _read(run_dir / "commentary_draft.md"), _read(run_dir / "commentary.md")
    if commentary.check(draft, a) or commentary.fill(draft, a) != final \
            or dashboard.render(a, final) != _read(run_dir / "dashboard.html"):
        raise ValueError("The commentary or dashboard doesn't match the checked draft. Run validate first.")

    stamp = {"by": by, "role": C.APPROVERS[by],
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (run_dir / "dashboard.html").write_text(dashboard.render(a, final, stamp), encoding="utf-8")
    return audit.log(run_dir, "approved", **stamp,
                     sha256={f: _fingerprint(run_dir / f) for f in FILES})


def cancel(run_dir: Path, reason: str) -> None:
    """Record that the approval no longer counts, and take the stamp off the dashboard."""
    audit.log(run_dir, "approval_cancelled", reason=reason)
    remove_stamp(run_dir)


def remove_stamp(run_dir: Path) -> None:
    a = json.loads(_read(run_dir / "analysis.json"))
    final = run_dir / "commentary.md"
    (run_dir / "dashboard.html").write_text(
        dashboard.render(a, _read(final) if final.exists() else None), encoding="utf-8")
