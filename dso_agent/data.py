"""Load and validate the four input files. Fails loudly on bad data rather than
guessing - a DSO built on a broken aging report should not reach a CFO.

Same files and column names as collections-agent, plus three checks that matter
more here because sales and past AR balances are rebuilt from both invoice files:
no invoice in both files, one as-of date, and nothing dated after it."""
from __future__ import annotations

import csv
import hashlib
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

REQUIRED = {
    "customer_master.csv": ["customer_id", "customer_name", "segment", "account_owner"],
    "ar_aging.csv": ["as_of_date", "customer_id", "invoice_id", "invoice_date", "due_date",
                     "original_amount", "open_amount"],
    "payment_history.csv": ["customer_id", "invoice_id", "invoice_date", "due_date",
                            "invoice_amount", "paid_date", "paid_amount"],
    "disputes.csv": ["dispute_id", "customer_id", "invoice_id", "reason",
                     "disputed_amount", "status"],
}


class DataError(ValueError):
    pass


@dataclass
class Dataset:
    as_of: date
    customers: dict[str, dict]
    open_invoices: list[dict]
    history: list[dict]
    disputes: list[dict]
    file_hashes: dict[str, str] = field(default_factory=dict)

    @property
    def invoices(self) -> list[dict]:
        """Paid and open invoices in one list, in the shape calc.py works with."""
        paid = [{"customer_id": h["customer_id"], "invoice_id": h["invoice_id"],
                 "invoice_date": h["invoice_date"], "due_date": h["due_date"],
                 "amount": h["invoice_amount"], "paid_date": h["paid_date"],
                 "open_amount": 0.0} for h in self.history]
        still_open = [{"customer_id": i["customer_id"], "invoice_id": i["invoice_id"],
                       "invoice_date": i["invoice_date"], "due_date": i["due_date"],
                       "amount": i["original_amount"], "paid_date": None,
                       "open_amount": i["open_amount"]} for i in self.open_invoices]
        return paid + still_open


def _read(path: Path) -> list[dict]:
    if not path.exists():
        raise DataError(f"Missing input file: {path}")
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    missing = [c for c in REQUIRED[path.name] if c not in (reader.fieldnames or [])]
    if missing:
        raise DataError(f"{path.name} is missing columns: {missing}")
    return rows


def _num(row: dict, col: str, file: str, key: str) -> float:
    try:
        value = float(row[col])
    except (TypeError, ValueError):
        value = math.nan
    if not math.isfinite(value):
        raise DataError(f"{file}: {key} has a non-numeric {col} ({row[col]!r})")
    return value


def _date(row: dict, col: str, file: str, key: str) -> date:
    try:
        return date.fromisoformat(row[col])
    except (TypeError, ValueError):
        raise DataError(f"{file}: {key} has an invalid {col} ({row[col]!r}), "
                        "expected YYYY-MM-DD") from None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_invoice(r: dict, file: str, customers: dict, as_of: date) -> None:
    if r["customer_id"] not in customers:
        raise DataError(f"{file}: {r['invoice_id']} has unknown customer {r['customer_id']}")
    if r["due_date"] < r["invoice_date"]:
        raise DataError(f"{file}: {r['invoice_id']} is due before it was issued")
    if r["invoice_date"] > as_of:
        raise DataError(f"{file}: {r['invoice_id']} is dated after the as-of date {as_of}")


def load(data_dir: str | Path) -> Dataset:
    d = Path(data_dir)
    cust_rows = _read(d / "customer_master.csv")
    customers = {}
    for r in cust_rows:
        if r["customer_id"] in customers:
            raise DataError(f"customer_master.csv: duplicate customer_id {r['customer_id']}")
        customers[r["customer_id"]] = r

    open_inv = _read(d / "ar_aging.csv")
    if not open_inv:
        raise DataError("ar_aging.csv has no rows, so there is no as-of date to report on")
    as_of_dates = {_date(r, "as_of_date", "ar_aging.csv", r["invoice_id"]) for r in open_inv}
    if len(as_of_dates) > 1:
        raise DataError("ar_aging.csv mixes as-of dates: "
                        f"{sorted(x.isoformat() for x in as_of_dates)}")
    as_of = as_of_dates.pop()

    for r in open_inv:
        for k in ("invoice_date", "due_date"):
            r[k] = _date(r, k, "ar_aging.csv", r["invoice_id"])
        for k in ("original_amount", "open_amount"):
            r[k] = _num(r, k, "ar_aging.csv", r["invoice_id"])
        if r["open_amount"] <= 0 or r["original_amount"] <= 0:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} has a zero or negative amount "
                            "(credits and unapplied cash belong in cash application)")
        if r["open_amount"] > r["original_amount"] + 0.005:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} open amount exceeds original amount")
        _check_invoice(r, "ar_aging.csv", customers, as_of)

    hist = _read(d / "payment_history.csv")
    for r in hist:
        for k in ("invoice_date", "due_date", "paid_date"):
            r[k] = _date(r, k, "payment_history.csv", r["invoice_id"])
        for k in ("invoice_amount", "paid_amount"):
            r[k] = _num(r, k, "payment_history.csv", r["invoice_id"])
        if r["invoice_amount"] <= 0:
            raise DataError(f"payment_history.csv: {r['invoice_id']} has a zero or negative amount")
        if r["paid_date"] < r["invoice_date"]:
            raise DataError(f"payment_history.csv: {r['invoice_id']} was paid before it was issued")
        if r["paid_date"] > as_of:
            raise DataError(f"payment_history.csv: {r['invoice_id']} was paid after the "
                            f"as-of date {as_of}")
        _check_invoice(r, "payment_history.csv", customers, as_of)

    open_ids = {r["invoice_id"] for r in open_inv}
    paid_ids = {r["invoice_id"] for r in hist}
    if len(open_ids) != len(open_inv):
        raise DataError("ar_aging.csv contains duplicate invoice_ids")
    if len(paid_ids) != len(hist):
        raise DataError("payment_history.csv contains duplicate invoice_ids")
    if open_ids & paid_ids:
        raise DataError("invoices listed as both open and paid (sales would be counted twice): "
                        f"{sorted(open_ids & paid_ids)[:5]}")

    disputes = _read(d / "disputes.csv")
    for r in disputes:
        r["disputed_amount"] = _num(r, "disputed_amount", "disputes.csv", r["dispute_id"])
        if r["disputed_amount"] <= 0:
            raise DataError(f"disputes.csv: {r['dispute_id']} has a zero or negative amount")
        if r["status"].lower() == "open" and r["invoice_id"] not in open_ids:
            raise DataError(f"disputes.csv: {r['dispute_id']} references {r['invoice_id']}, "
                            "which is not on the open AR aging")

    currencies = {r.get("currency") or "USD" for r in open_inv + cust_rows}
    if len(currencies) > 1:
        raise DataError(f"mixed currencies {sorted(currencies)}: convert to one currency before running")

    hashes = {name: _sha256(d / name) for name in REQUIRED}
    return Dataset(as_of, customers, open_inv, hist, disputes, hashes)
