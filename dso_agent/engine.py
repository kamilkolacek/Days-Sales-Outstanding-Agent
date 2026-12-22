"""Turn a Dataset into the DSO analysis.

Output is a plain dict (saved as analysis.json). Every number Claude quotes
must come from this file."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from . import bridge, calc, config as C
from .data import Dataset


def policy_hash() -> str:
    """Fingerprint of config.py, so a changed definition is visible on every run."""
    return hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest()


def analyze(ds: Dataset, run_id: str) -> dict:
    trend = [calc.metrics_at(ds.invoices, d) for d in calc.month_ends(ds.as_of, C.TREND_MONTHS)]
    names = {cid: c["customer_name"] for cid, c in ds.customers.items()}
    bridges = [bridge.build(ds.invoices, calc.month_ends(ds.as_of, n + 1)[0], ds.as_of, names)
               for n in C.BRIDGE_MONTHS_BACK]
    return {
        "run_id": run_id,
        "as_of": ds.as_of.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_hashes": ds.file_hashes,
        "policy_hash": policy_hash(),
        "policy": {k: getattr(C, k) for k in dir(C) if k.isupper()},
        "portfolio": {**trend[-1], "customers": len(ds.customers)},
        "trend": trend,
        "bridges": [b for b in bridges if b],
    }
