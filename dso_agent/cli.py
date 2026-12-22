"""Command-line entry point:  python3 -m dso_agent <command>

  analyze    Calculate the metrics and the DSO change bridge, and write a new
             run folder with analysis.json and dashboard.html
  facts      List the facts Claude may use in the commentary (add words to filter)
  validate   Check commentary_draft.md, fill in its numbers, add it to the dashboard
  approve    Record a person's approval of a run (interactive terminal only)
  status     Show whether a run is approved, and cancel the approval if a file changed
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import approval, audit, commentary, config, dashboard, engine, facts, ledger
from .data import DataError, load


def _fmt(x: float) -> str:
    return f"${x:,.0f}"


def _show(x: float | None, suffix: str = "") -> str:
    return "n/a" if x is None else f"{x}{suffix}"


def _print_bridge(b: dict) -> None:
    print(f"\n  Why DSO moved, {b['period_start']} to {b['period_end']}")
    print(f"    {'Opening DSO':<30} {b['opening_dso']:>7.2f}")
    for r in b["steps"]:
        split = (f"   (past due {r['days_past_due_ar']:+.2f}, not yet due {r['days_not_yet_due_ar']:+.2f})"
                 if "days_past_due_ar" in r else "")
        print(f"    {r['label'][:30]:<30} {r['days']:>+7.2f}{split}")
    print(f"    {'Closing DSO':<30} {b['closing_dso']:>7.2f}   (change {b['change']:+.2f})")
    u = b["undated_payments"]
    if u:
        print(f"    Note: {_fmt(u['amount'])} of partial payments have no date. If they arrived after "
              f"{b['period_start']},\n    the change is {u['change_if_received_later']:+.2f} days, "
              f"not {b['change']:+.2f}.")


def cmd_analyze(a) -> None:
    try:
        ds = load(a.data)
    except DataError as e:
        sys.exit(f"DATA ERROR: {e}")
    runs = Path(a.out) / "runs"
    run_id = f"{ds.as_of.isoformat()}_{datetime.now().strftime('%H%M%S')}"
    run_dir = runs / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    res = engine.analyze(ds, run_id)
    (run_dir / "analysis.json").write_text(json.dumps(res, indent=2))
    approval.record_analysis(run_dir)
    (run_dir / "dashboard.html").write_text(dashboard.render(res), encoding="utf-8")
    (runs / "LATEST").write_text(run_id)

    p = res["portfolio"]
    print(f"Run {run_id}  (as of {res['as_of']})  ->  {run_dir}")
    print(f"  Total AR {_fmt(p['total_ar'])} | past due {_fmt(p['past_due'])} ({p['pct_past_due']:.0%})")
    print(f"  DSO {_show(p['dso'])} | best possible {_show(p['best_possible_dso'])} | "
          f"average days delinquent {_show(p['average_days_delinquent'])}")
    print(f"  Collection effectiveness {_show(p['collection_effectiveness_index'], '%')} "
          f"({_fmt(p['collected'])} collected of {_fmt(p['collectible'])} collectible)")
    print(f"  {ledger.headline(res)}")
    print("\n  Period end    Total AR     DSO   Best    ADD    CEI")
    for t in res["trend"]:
        print(f"  {t['period_end']}  {_fmt(t['total_ar']):>10}  {_show(t['dso']):>6} "
              f"{_show(t['best_possible_dso']):>6} {_show(t['average_days_delinquent']):>6} "
              f"{_show(t['collection_effectiveness_index'], '%'):>6}")
    for b in res["bridges"]:
        _print_bridge(b)
    print(f"\n  Dashboard: {run_dir / 'dashboard.html'}")


def _load_run(out: str, run: str) -> tuple[Path, dict]:
    runs = Path(out) / "runs"
    if run == "latest":
        if not (runs / "LATEST").exists():
            sys.exit("No runs yet. Run: python3 -m dso_agent analyze")
        run = (runs / "LATEST").read_text().strip()
    if not (runs / run / "analysis.json").exists():
        sys.exit(f"Run not found: {runs / run}")
    return runs / run, json.loads((runs / run / "analysis.json").read_text())


def cmd_facts(a) -> None:
    _, res = _load_run(a.out, a.run)
    for k, v in facts.build(res).items():
        if all(w.lower() in f"{k} {v}".lower() for w in a.words):
            print(f"{{{{{k}}}}}  {v}")


def cmd_validate(a) -> None:
    run_dir, res = _load_run(a.out, a.run)
    draft = run_dir / "commentary_draft.md"
    if not draft.exists():
        sys.exit(f"No commentary yet. Write {draft} first.")
    text = draft.read_text(encoding="utf-8")
    errors = commentary.check(text, res)
    final = None if errors else commentary.fill(text, res)
    state, entry, why = approval.status(run_dir)
    if state == "APPROVED" and final == (run_dir / "commentary.md").read_text(encoding="utf-8"):
        print(f"PASS: nothing changed, and this run is still {why}")
        return
    if state in ("APPROVED", "CHANGED"):
        reason = why if state == "CHANGED" else "the commentary draft changed after approval"
        approval.cancel(run_dir, reason)
        print(f"APPROVAL CANCELLED: {reason}")
    if errors:
        # never leave an older, passing version looking current
        (run_dir / "commentary.md").unlink(missing_ok=True)
        (run_dir / "dashboard.html").write_text(dashboard.render(res), encoding="utf-8")
        print(f"FAIL: {len(errors)} problem(s) in {draft}")
        for e in errors:
            print(f"  {e}")
        sys.exit(1)
    (run_dir / "commentary.md").write_text(final, encoding="utf-8")
    (run_dir / "dashboard.html").write_text(dashboard.render(res, final), encoding="utf-8")
    print(f"PASS: {len(commentary.BLANK.findall(text))} numbers and dates filled in from the analysis")
    print(f"  Commentary: {run_dir / 'commentary.md'}\n  Dashboard:  {run_dir / 'dashboard.html'}")
    print("  Next: the controller reviews both, then approves the run in their own terminal:")
    print(f"        python3 -m dso_agent approve --by \"{next(iter(config.APPROVERS))}\"")


def cmd_approve(a) -> None:
    if not sys.stdin.isatty():
        sys.exit("'approve' must be run by a person in an interactive terminal. "
                 "Claude can't approve its own work.")
    run_dir, res = _load_run(a.out, a.run)
    final = run_dir / "commentary.md"
    if not final.exists():
        sys.exit("There is no checked commentary to approve. Run: python3 -m dso_agent validate")
    p = res["portfolio"]
    print(f"\nRun {run_dir.name} (as of {res['as_of']}): DSO {_show(p['dso'])}, "
          f"total AR {_fmt(p['total_ar'])}, past due {_fmt(p['past_due'])}\n")
    print(final.read_text(encoding="utf-8"))
    print(f"GENERAL LEDGER: {ledger.headline(res)}.\n  {ledger.detail(res)}\n")
    print(f"Also check the dashboard: {run_dir / 'dashboard.html'}")
    if input(f"Type {run_dir.name} to approve this run as {a.by}: ").strip() != run_dir.name:
        sys.exit("Not approved.")
    try:
        approval.approve(run_dir, a.by)
    except ValueError as e:
        sys.exit(f"Not approved. {e}")
    print(f"Approved by {a.by}. The dashboard now says so: {run_dir / 'dashboard.html'}")
    print(f"  Keep this code with your records: {audit.head_hash(run_dir)}")


def cmd_status(a) -> None:
    run_dir, _ = _load_run(a.out, a.run)
    state, entry, why = approval.status(run_dir)
    if state == "CHANGED":
        approval.cancel(run_dir, why)
        state = "CANCELLED"
    elif state == "LOG_BROKEN":
        approval.remove_stamp(run_dir)
    print(f"Run {run_dir.name}: {state.replace('_', ' ')} ({why})")
    if entry and state == "APPROVED":
        d = entry["details"]
        print(f"  {d['by']}, {d['role'].replace('_', ' ')}, at {d['at']}, computer user {entry['actor']}")
    print(f"  Audit log code: {audit.head_hash(run_dir) if state != 'LOG_BROKEN' else 'not available'}")
    if state != "APPROVED":
        sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(prog="dso_agent", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("analyze")
    s.add_argument("--data", default="data", help="folder with the input CSVs")
    s.add_argument("--out", default="output", help="where run folders are written")
    s.set_defaults(fn=cmd_analyze)
    for name, fn in (("facts", cmd_facts), ("validate", cmd_validate),
                     ("approve", cmd_approve), ("status", cmd_status)):
        s = sub.add_parser(name)
        s.add_argument("--run", default="latest", help="run id, or latest")
        s.add_argument("--out", default="output", help="where run folders are written")
        if name == "facts":
            s.add_argument("words", nargs="*", help="only show facts containing these words")
        if name == "approve":
            s.add_argument("--by", required=True, help="your name, as listed in config.APPROVERS")
        s.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)
