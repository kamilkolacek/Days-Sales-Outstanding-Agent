"""The DSO change bridge: why DSO moved between two dates.

DSO = AR / sales x 90, so it moves for two reasons. The bridge takes them in order:

  1. Sales volume: keep AR at its opening balance and change only the sales.
         opening AR / closing sales x 90  -  opening AR / opening sales x 90
  2. Each customer's AR: with sales now at the closing level, change each balance.
         (customer's closing AR - customer's opening AR) / closing sales x 90

These add up to the total change exactly, with nothing left over. Each customer's
part is also split into past-due AR (lateness) and AR that is not due yet (billing)."""
from __future__ import annotations

from datetime import date, timedelta

from . import calc, config as C


def _r(x: float) -> float:
    return round(x, 2) + 0.0            # + 0.0 turns -0.0 into 0.0


def _by_customer(invoices: list[dict], d: date) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in invoices:
        c = out.setdefault(i["customer_id"], {"ar": 0.0, "past_due": 0.0})
        owed = calc.open_at(i, d)
        c["ar"] += owed
        if calc.days_past_due(i["due_date"], d) > 0:
            c["past_due"] += owed
    return out


def _window_sales(invoices: list[dict], d: date) -> float:
    return calc.sales_between(invoices, d - timedelta(days=C.WINDOW_DAYS), d)


def split_change(invoices: list[dict], start: date, end: date) -> dict | None:
    """The bridge without any rounding. None when either date has no sales."""
    sales0, sales1 = _window_sales(invoices, start), _window_sales(invoices, end)
    if not sales0 or not sales1:
        return None
    before, after = _by_customer(invoices, start), _by_customer(invoices, end)
    ar0, ar1 = calc.ar_at(invoices, start), calc.ar_at(invoices, end)

    def days(amount: float) -> float:
        return amount / sales1 * C.WINDOW_DAYS

    customers = []
    for cid in before:
        change = after[cid]["ar"] - before[cid]["ar"]
        late = after[cid]["past_due"] - before[cid]["past_due"]
        customers.append({
            "customer_id": cid,
            "opening_ar": before[cid]["ar"],
            "closing_ar": after[cid]["ar"],
            "ar_change": change,
            "days": days(change),
            "days_past_due_ar": days(late),
            "days_not_yet_due_ar": days(change - late),
        })
    opening = ar0 / sales0 * C.WINDOW_DAYS
    return {
        "opening_sales": sales0, "closing_sales": sales1,
        "opening_ar": ar0, "closing_ar": ar1,
        "opening_dso": opening, "closing_dso": days(ar1),
        "change": days(ar1) - opening,
        "sales_volume": days(ar0) - opening,
        "customers": customers,
    }


def _undated_payments(invoices: list[dict], start: date, end: date, base: dict) -> dict | None:
    """The aging file shows partial payments but not when they arrived, and the
    bridge assumes they arrived before the opening date. This works out the other
    extreme: all of them arrived after it, so opening AR was higher."""
    affected = [i for i in invoices if i["paid_date"] is None and i["invoice_date"] <= start
                and i["amount"] - i["open_amount"] > 0.005]
    if not affected:
        return None
    ids = {i["invoice_id"] for i in affected}
    # treat the paid part as a separate invoice that was settled on the closing date
    paid_parts = [{**i, "amount": i["amount"] - i["open_amount"], "open_amount": 0.0,
                   "paid_date": end} for i in affected]
    rest = [{**i, "amount": i["open_amount"]} if i["invoice_id"] in ids else i for i in invoices]
    other = split_change(rest + paid_parts, start, end)
    base_days = {c["customer_id"]: c["days"] for c in base["customers"]}
    other_days = {c["customer_id"]: c["days"] for c in other["customers"]}
    return {
        "invoice_ids": sorted(ids),
        "amount": _r(sum(p["amount"] for p in paid_parts)),
        "opening_dso_if_received_later": _r(other["opening_dso"]),
        "change_if_received_later": _r(other["change"]),
        "customers": [{"customer_id": cid, "days": _r(base_days[cid]),
                       "days_if_received_later": _r(other_days[cid])}
                      for cid in sorted({i["customer_id"] for i in affected})],
    }


def steps(b: dict, show: int) -> list[dict]:
    """The bridge as a short list to print or draw: sales volume, the customers who
    moved DSO most, and everyone else (including rounding). Each step starts where
    the last one ended, so the final 'to' is the total change."""
    top = sorted(b["customers"], key=lambda c: (-abs(c["days"]), c["customer_id"]))[:show]
    rows = [{"label": "Sales volume", "days": b["sales_volume"]}]
    rows += [{"label": c["customer_name"], "days": c["days"], "days_past_due_ar": c["days_past_due_ar"],
              "days_not_yet_due_ar": c["days_not_yet_due_ar"]}
             for c in sorted(top, key=lambda c: (-c["days"], c["customer_id"]))]
    others = len(b["customers"]) - len(top)
    if others:
        rows.append({"label": f"Other {others} customers",
                     "days": _r(b["change"] - sum(r["days"] for r in rows))})
    at = 0.0
    for r in rows:
        r["from"], at = _r(at), at + r["days"]
        r["to"] = _r(at)
    return rows


def build(invoices: list[dict], start: date, end: date, names: dict[str, str]) -> dict | None:
    """The bridge as saved in analysis.json: days to 2 decimals, largest increase first."""
    raw = split_change(invoices, start, end)
    if raw is None:
        return None
    customers = [{
        "customer_id": c["customer_id"],
        "customer_name": names[c["customer_id"]],
        **{k: _r(v) for k, v in c.items() if k != "customer_id"},
    } for c in sorted(raw["customers"], key=lambda c: (-c["days"], c["customer_id"]))]
    out = {"period_start": start.isoformat(), "period_end": end.isoformat(),
           **{k: _r(v) for k, v in raw.items() if k != "customers"}}
    customer_ar = sum(c["days"] for c in raw["customers"])
    out["customer_ar"] = _r(customer_ar)
    # Each line is rounded, so they can miss the total by a hair. Show that gap, don't hide it.
    out["rounding"] = _r(out["change"] - out["sales_volume"] - sum(c["days"] for c in customers))
    out["customers"] = customers
    out["steps"] = steps(out, C.BRIDGE_TOP_CUSTOMERS)
    out["undated_payments"] = _undated_payments(invoices, start, end, raw)
    return out
