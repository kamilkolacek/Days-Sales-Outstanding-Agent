"""Accounts to act on: who holds the past-due AR, and how many days of DSO it is
worth. Ranked by balance only. Risk scoring stays in collections-agent."""
from __future__ import annotations

from . import calc, config as C
from .data import Dataset


def past_due_accounts(ds: Dataset, sales: float, month_bridge: dict | None) -> list[dict]:
    disputed = {d["invoice_id"]: d for d in ds.disputes if d["status"].lower() == "open"}
    moved = {c["customer_id"]: c["days"] for c in month_bridge["customers"]} if month_bridge else {}
    late: dict[str, list[dict]] = {}
    for i in ds.open_invoices:
        if calc.days_past_due(i["due_date"], ds.as_of) > 0:
            late.setdefault(i["customer_id"], []).append(i)
    rows = []
    for cid, invs in late.items():
        amount = sum(i["open_amount"] for i in invs)
        rows.append({
            "customer_id": cid,
            "customer_name": ds.customers[cid]["customer_name"],
            "account_owner": ds.customers[cid]["account_owner"],
            "past_due": round(amount, 2),
            # DSO would be this many days lower if the balance were collected
            "dso_days": round(amount / sales * C.WINDOW_DAYS, 2) if sales else None,
            "oldest_days_past_due": max(calc.days_past_due(i["due_date"], ds.as_of) for i in invs),
            # full balance of past-due invoices with an open dispute
            "past_due_in_dispute": round(sum(i["open_amount"] for i in invs
                                             if i["invoice_id"] in disputed), 2),
            # what the customer actually contests, which can be less than the invoice
            "disputes": [{k: disputed[i["invoice_id"]][k] for k in
                          ("dispute_id", "invoice_id", "reason", "disputed_amount")}
                         for i in invs if i["invoice_id"] in disputed],
            "dso_change_since_last_month": moved.get(cid),
        })
    return sorted(rows, key=lambda r: (-r["past_due"], r["customer_id"]))
