"""Turn a Dataset into the DSO analysis.

Output is a plain dict (saved as analysis.json). Every number Claude quotes
must come from this file."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from . import accounts, bridge, calc, config as C, ledger
from .data import Dataset


def policy_hash() -> str:
    """Fingerprint of config.py, so a changed definition is visible on every run."""
    return hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest()


def change_since_last_month(trend: list[dict]) -> dict:
    """Movement in the four headline numbers, from the figures as shown (1 decimal)."""
    keys = ("dso", "best_possible_dso", "average_days_delinquent", "collection_effectiveness_index")
    now, before = trend[-1], trend[-2]
    return {"since": before["period_end"],
            **{k: None if now[k] is None or before[k] is None else round(now[k] - before[k], 1)
               for k in keys}}


def analyze(ds: Dataset, run_id: str) -> dict:
    trend = [calc.metrics_at(ds.invoices, d) for d in calc.month_ends(ds.as_of, C.TREND_MONTHS)]
    names = {cid: c["customer_name"] for cid, c in ds.customers.items()}
    bridges = [bridge.build(ds.invoices, calc.month_ends(ds.as_of, n + 1)[0], ds.as_of, names)
               for n in C.BRIDGE_MONTHS_BACK]
    bridges = [b for b in bridges if b]
    last_month = next((b for b in bridges if b["period_start"] == trend[-2]["period_end"]), None)
    past_due = accounts.past_due_accounts(ds, trend[-1]["sales_90d"], last_month)
    total_past_due = trend[-1]["past_due"]
    top_past_due = sum(a["past_due"] for a in past_due[:C.TOP_ACCOUNTS])
    return {
        "run_id": run_id,
        "as_of": ds.as_of.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_hashes": ds.file_hashes,
        "policy_hash": policy_hash(),
        "policy": {k: getattr(C, k) for k in dir(C) if k.isupper()},
        "portfolio": {**trend[-1], "customers": len(ds.customers)},
        "ledger": ledger.compare(ds.ledger, trend[-1]["total_ar"]),
        "change_since_last_month": change_since_last_month(trend),
        "trend": trend,
        "bridges": bridges,
        "past_due_accounts": past_due,
        "top_accounts_share": round(top_past_due / total_past_due, 4) if total_past_due else 0,
    }
