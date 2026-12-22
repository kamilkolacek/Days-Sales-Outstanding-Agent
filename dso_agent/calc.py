"""Deterministic math: aging, DSO, Best Possible DSO, Average Days Delinquent and
the Collection Effectiveness Index. No judgment lives here - only arithmetic that
can be unit-tested. The DSO formulas are the same ones collections-agent uses."""
from __future__ import annotations

from datetime import date, timedelta

from . import config as C


# ----------------------------------------------------------------- aging -----
def days_past_due(due: date, as_of: date) -> int:
    return (as_of - due).days


def bucket(dpd: int) -> str:
    for label, lo, hi in C.BUCKETS:
        if (lo is None or dpd >= lo) and (hi is None or dpd <= hi):
            return label
    raise ValueError(dpd)


# ------------------------------------------------- balances and sales -------
def open_at(inv: dict, d: date) -> float:
    """How much of one invoice was still owed at the end of day d."""
    if inv["invoice_date"] > d:
        return 0.0                      # not billed yet
    if inv["paid_date"] is None:
        # Still open today. The aging file has no date for partial payments, so
        # they are treated as received before d (same as collections-agent).
        return inv["open_amount"]
    return inv["amount"] if inv["paid_date"] > d else 0.0


def ar_at(invoices: list[dict], d: date) -> float:
    """Total AR at date d, rebuilt from invoice and payment dates."""
    return sum(open_at(i, d) for i in invoices)


def aging_at(invoices: list[dict], d: date) -> dict[str, float]:
    """AR at date d, split by how far past due each invoice was on that date."""
    out = {label: 0.0 for label, _, _ in C.BUCKETS}
    for i in invoices:
        out[bucket(days_past_due(i["due_date"], d))] += open_at(i, d)
    return out


def sales_between(invoices: list[dict], start: date, end: date) -> float:
    """Credit sales billed after start, up to and including end."""
    return sum(i["amount"] for i in invoices if start < i["invoice_date"] <= end)


# --------------------------------------------------------------- metrics -----
def dso(ar: float, sales: float, days: int) -> float | None:
    """AR / credit sales x days. None when there were no sales to divide by."""
    return round(ar / sales * days, 1) if sales else None


def cei(beginning_ar: float, sales: float, ending_ar: float, ending_current: float) -> float | None:
    """Collection Effectiveness Index, in percent:

        (beginning AR + sales - ending total AR)
        ----------------------------------------  x 100
        (beginning AR + sales - ending current AR)

    Top: what was collected. Bottom: what could have been collected, because AR
    that is not due yet is left out. 100 means nothing is past due."""
    collectible = beginning_ar + sales - ending_current
    return round((beginning_ar + sales - ending_ar) / collectible * 100, 1) if collectible > 0 else None


def metrics_at(invoices: list[dict], d: date) -> dict:
    """Every headline metric as of one date, with the inputs behind it."""
    start = d - timedelta(days=C.WINDOW_DAYS)
    aging = aging_at(invoices, d)
    ending = ar_at(invoices, d)
    beginning = ar_at(invoices, start)
    sales = sales_between(invoices, start, d)
    actual = dso(ending, sales, C.WINDOW_DAYS)
    best = dso(aging["current"], sales, C.WINDOW_DAYS)
    return {
        "period_end": d.isoformat(),
        "window_start": start.isoformat(),
        "beginning_ar": round(beginning, 2),
        "sales_90d": round(sales, 2),
        "total_ar": round(ending, 2),
        "current": round(aging["current"], 2),
        "past_due": round(ending - aging["current"], 2),
        "pct_past_due": round((ending - aging["current"]) / ending, 4) if ending else 0,
        "aging": {k: round(v, 2) for k, v in aging.items()},
        "dso": actual,
        "best_possible_dso": best,
        "average_days_delinquent": round(actual - best, 1) if actual is not None else None,
        "collected": round(beginning + sales - ending, 2),
        "collectible": round(beginning + sales - aging["current"], 2),
        "collection_effectiveness_index": cei(beginning, sales, ending, aging["current"]),
    }


def month_ends(as_of: date, months: int) -> list[date]:
    """The as-of date and the month-ends before it, oldest first."""
    out, d = [as_of], as_of
    while len(out) < months:
        d = d.replace(day=1) - timedelta(days=1)
        out.append(d)
    return list(reversed(out))
