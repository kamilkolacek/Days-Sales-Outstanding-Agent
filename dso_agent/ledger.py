"""Tie total AR to the general ledger.

The controller enters the ledger balance in gl_balance.csv. This compares it with the
open invoices, to the cent. It only reports a difference. A person finds the reason."""
from __future__ import annotations

NOT_ENTERED = {"status": "NOT_ENTERED", "balance": None, "total_ar": None, "difference": None,
               "accounts": []}


def compare(accounts: list[dict], total_ar: float) -> dict:
    """difference = ledger balance - total AR, so a plus means the ledger is higher."""
    if not accounts:
        return {**NOT_ENTERED, "total_ar": total_ar}
    balance = round(sum(r["gl_balance"] for r in accounts), 2)
    difference = round(balance - total_ar, 2)
    return {
        "status": "DIFFERS" if difference else "MATCHES",
        "balance": balance,
        "total_ar": total_ar,
        "difference": difference,
        "accounts": [{"gl_account": r["gl_account"], "gl_balance": r["gl_balance"]} for r in accounts],
    }


def result(a: dict) -> dict:
    """The comparison saved in an analysis. Runs made before this check have none."""
    return a.get("ledger") or NOT_ENTERED


def money(x: float) -> str:
    """With cents, because a small difference still needs an explanation."""
    return f"${x:,.2f}" if x >= 0 else f"-${-x:,.2f}"


def headline(a: dict) -> str:
    r = result(a)
    if r["status"] == "NOT_ENTERED":
        return "Total AR has not been checked against the general ledger"
    if r["status"] == "MATCHES":
        return "Total AR matches the general ledger"
    return f"Total AR does not match the general ledger: {money(abs(r['difference']))} difference"


def detail(a: dict) -> str:
    r = result(a)
    if r["status"] == "NOT_ENTERED":
        return "No ledger balance was entered. Add it to gl_balance.csv and run analyze again."
    if r["status"] == "MATCHES":
        return f"Both are {money(r['balance'])}."
    side = "higher" if r["difference"] > 0 else "lower"
    return (f"The ledger is {money(r['balance'])} and the open invoices add up to {money(r['total_ar'])}, "
            f"so the ledger is {side}. The controller needs to confirm the reason.")
