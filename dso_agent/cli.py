"""Command-line entry point:  python3 -m dso_agent <command>

  analyze    Calculate the metrics and the DSO change bridge, and write a new
             run folder with analysis.json and dashboard.html
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import dashboard, engine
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
    (run_dir / "dashboard.html").write_text(dashboard.render(res), encoding="utf-8")
    (runs / "LATEST").write_text(run_id)

    p = res["portfolio"]
    print(f"Run {run_id}  (as of {res['as_of']})  ->  {run_dir}")
    print(f"  Total AR {_fmt(p['total_ar'])} | past due {_fmt(p['past_due'])} ({p['pct_past_due']:.0%})")
    print(f"  DSO {_show(p['dso'])} | best possible {_show(p['best_possible_dso'])} | "
          f"average days delinquent {_show(p['average_days_delinquent'])}")
    print(f"  Collection effectiveness {_show(p['collection_effectiveness_index'], '%')} "
          f"({_fmt(p['collected'])} collected of {_fmt(p['collectible'])} collectible)")
    print("\n  Period end    Total AR     DSO   Best    ADD    CEI")
    for t in res["trend"]:
        print(f"  {t['period_end']}  {_fmt(t['total_ar']):>10}  {_show(t['dso']):>6} "
              f"{_show(t['best_possible_dso']):>6} {_show(t['average_days_delinquent']):>6} "
              f"{_show(t['collection_effectiveness_index'], '%'):>6}")
    for b in res["bridges"]:
        _print_bridge(b)
    print(f"\n  Dashboard: {run_dir / 'dashboard.html'}")


def main() -> None:
    ap = argparse.ArgumentParser(prog="dso_agent", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("analyze")
    s.add_argument("--data", default="data", help="folder with the four input CSVs")
    s.add_argument("--out", default="output", help="where run folders are written")
    s.set_defaults(fn=cmd_analyze)
    a = ap.parse_args()
    a.fn(a)
