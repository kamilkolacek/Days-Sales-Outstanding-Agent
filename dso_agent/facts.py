"""Every number Claude may use in the commentary, already worded.

Claude writes {{dso}} and Python fills in "74.4 days". Direction is worded here too
("rose 5.3 days"), so the commentary can't say DSO fell when it rose."""
from __future__ import annotations

from datetime import date

from . import ledger


def _money(x: float) -> str:
    return f"${x:,.0f}"


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _unit(x: float | None, places: int, unit: str = "days") -> str:
    if x is None:
        return "not available"
    return f"{x:.{places}f}%" if unit == "%" else f"{x:.{places}f} {unit}"


def _worded(x: float | None, places: int, up: str, down: str, none: str, unit: str = "days") -> str:
    if x is None:
        return "is not available"
    if round(x, places) == 0:
        return none
    return f"{up if x > 0 else down} {abs(x):.{places}f} {unit}"


def _moved(x: float | None, places: int, unit: str = "days") -> str:
    return _worded(x, places, "rose", "fell", "was unchanged", unit)


def _effect(x: float | None) -> str:
    return _worded(x, 2, "added", "removed", "had no measurable effect")


def _ledger(r: dict) -> str:
    """Reads correctly in "The general ledger balance {{ledger.compared}} total AR"."""
    if r["status"] == "NOT_ENTERED":
        return "was not entered, so it has not been compared with"
    if r["status"] == "MATCHES":
        return "matches"
    return f"is {ledger.money(abs(r['difference']))} {'higher' if r['difference'] > 0 else 'lower'} than"


def build(a: dict) -> dict[str, str]:
    p, change, first = a["portfolio"], a["change_since_last_month"], a["trend"][0]
    f = {
        "as_of": _day(a["as_of"]),
        "last_month": _day(change["since"]),
        "trend_start": _day(first["period_end"]),
        "window": f"{a['policy']['WINDOW_DAYS']} days",
        "total_ar": _money(p["total_ar"]),
        "past_due": _money(p["past_due"]),
        "past_due_share": f"{p['pct_past_due']:.0%}",
        "not_due_yet": _money(p["current"]),
        "collected": _money(p["collected"]),
        "collectible": _money(p["collectible"]),
        "top_accounts_count": str(min(a["policy"]["TOP_ACCOUNTS"], len(a["past_due_accounts"]))),
        "top_accounts_share": f"{a['top_accounts_share']:.0%}",
    }
    gl = ledger.result(a)
    f["ledger.compared"] = _ledger(gl)
    if gl["balance"] is not None:
        f["ledger.balance"] = ledger.money(gl["balance"])
    for name, key, unit in (("dso", "dso", "days"), ("best_possible_dso", "best_possible_dso", "days"),
                            ("days_delinquent", "average_days_delinquent", "days"),
                            ("effectiveness", "collection_effectiveness_index", "%")):
        points = "points" if unit == "%" else unit
        f[name] = _unit(p[key], 1, unit)
        f[f"{name}.last_month"] = _unit(a["trend"][-2][key], 1, unit)
        f[f"{name}.trend_start"] = _unit(first[key], 1, unit)
        f[f"{name}.moved"] = _moved(change[key], 1, points)
        since_start = None if p[key] is None or first[key] is None else p[key] - first[key]
        f[f"{name}.moved_since_trend_start"] = _moved(since_start, 1, points)
    for label, amount in p["aging"].items():
        f[f"aging.{label}"] = _money(amount)

    for b in a["bridges"]:
        k = ("month" if b["period_start"] == change["since"] else
             "trend" if b["period_start"] == first["period_end"] else b["period_start"])
        f[f"{k}.sales_volume"] = _effect(b["sales_volume"])
        for c in b["customers"]:
            cid = c["customer_id"]
            f[f"{k}.{cid}.effect"] = _effect(c["days"])
            f[f"{k}.{cid}.effect_past_due"] = _effect(c["days_past_due_ar"])
            f[f"{k}.{cid}.effect_not_due_yet"] = _effect(c["days_not_yet_due_ar"])
            f[f"{k}.{cid}.opening_ar"] = _money(c["opening_ar"])
            f[f"{k}.{cid}.closing_ar"] = _money(c["closing_ar"])
        u = b["undated_payments"]
        if u:
            f[f"{k}.undated.amount"] = _money(u["amount"])
            f[f"{k}.undated.dso_moved"] = _moved(u["change_if_received_later"], 1)
            for c in u["customers"]:
                f[f"{k}.{c['customer_id']}.effect_if_received_later"] = _effect(c["days_if_received_later"])

    for r in a["past_due_accounts"]:
        k = f"account.{r['customer_id']}"
        f[f"{k}.past_due"] = _money(r["past_due"])
        f[f"{k}.dso_days"] = _unit(r["dso_days"], 2)
        n = r["oldest_days_past_due"]
        f[f"{k}.oldest"] = f"{n} day{'' if n == 1 else 's'} past due"
        if r["past_due_in_dispute"]:
            f[f"{k}.disputed_invoices"] = _money(r["past_due_in_dispute"])
            f[f"{k}.amount_disputed"] = _money(sum(d["disputed_amount"] for d in r["disputes"]))
    return f
