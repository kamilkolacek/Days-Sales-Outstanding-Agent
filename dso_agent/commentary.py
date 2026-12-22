"""Check Claude's commentary, then fill in the numbers.

Claude writes commentary_draft.md with blanks such as {{dso}} and never types a
number. This file checks the draft and fills each blank from the analysis.

  K1  It is a draft by Claude for this run. Only a person can approve it.
  K2  Every blank is a fact Python calculated.
  K3  No number is typed by hand, in digits or in words.
  K4  A customer's number follows that customer's name in the same sentence.
  K5  The required sections are there, every top account is named, and disputes,
      data gaps and any general ledger difference are disclosed.
  K6  No links, email addresses or HTML."""
from __future__ import annotations

import re

from . import facts as F, ledger

SECTIONS = ["Summary", "Why DSO moved", "Accounts to act on", "Data gaps"]
BLANK = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")
CUSTOMER_BLANK = re.compile(r"^(?:month|trend|account|\d{4}-\d\d-\d\d)\.(.+)\.[a-z_]+$")
NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|dozen|"
    r"half|halves|halved|third|thirds|quarters?|twice|double[ds]?|doubling|triple[ds]?|tripling|"
    r"percent|percentage)\b", re.I)


def split_draft(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"---\n(.*?)\n---\n(.*)", text.replace("\r\n", "\n"), re.S)
    if not m:
        return {}, text
    meta = dict((x.strip() for x in line.split(":", 1)) for line in m[1].splitlines() if ":" in line)
    return meta, m[2].strip()


def _sections(body: str) -> dict[str, str]:
    parts = re.split(r"^## +(.+?) *$", body, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def _sentences(body: str) -> list[str]:
    return [s for line in body.splitlines() for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]


def check(text: str, a: dict) -> list[str]:
    """Return every problem found. An empty list means the draft passed."""
    meta, body = split_draft(text)
    facts = F.build(a)
    names = {c["customer_id"]: c["customer_name"] for b in a["bridges"] for c in b["customers"]}
    names.update({r["customer_id"]: r["customer_name"] for r in a["past_due_accounts"]})
    errors = []

    for key, want in (("run_id", a["run_id"]), ("status", "DRAFT"), ("drafted_by", "claude")):
        if meta.get(key) != want:
            errors.append(f"K1: '{key}' must be '{want}', found '{meta.get(key, '')}'")

    used = BLANK.findall(body)
    errors += [f"K2: {{{{{k}}}}} is not a known fact" for k in dict.fromkeys(used) if k not in facts]
    left_over = BLANK.sub("", body)
    if "{{" in left_over or "}}" in left_over:
        errors.append("K2: a blank is not closed properly")

    typed = left_over
    for name in sorted(names.values(), key=len, reverse=True):
        typed = typed.replace(name, "")              # a customer name may contain a number
    for found in re.findall(r"[^\s]*\d[^\s]*", typed) + [m[0] for m in NUMBER_WORDS.finditer(typed)]:
        errors.append(f"K3: '{found}' is typed by hand; use a blank instead")

    for sentence in _sentences(body):
        for m in BLANK.finditer(sentence):
            c = CUSTOMER_BLANK.match(m[1])
            if not c or c[1] not in names:
                continue
            before = {cid: sentence.rfind(n, 0, m.start()) for cid, n in names.items()}
            nearest = max(before, key=before.get)
            if before[nearest] < 0 or names[nearest] != names[c[1]]:
                errors.append(f"K4: {{{{{m[1]}}}}} belongs to {names[c[1]]}, so that name must be the "
                              "last customer named before it in the same sentence")

    sections = _sections(body)
    errors += [f"K5: section '## {s}' is missing or empty" for s in SECTIONS if not sections.get(s, "").strip()]
    acting = sections.get("Accounts to act on", "")
    for r in a["past_due_accounts"][:a["policy"]["TOP_ACCOUNTS"]]:
        if r["customer_name"] not in acting:
            errors.append(f"K5: '{r['customer_name']}' is a top account but is not in 'Accounts to act on'")
        if r["disputes"] and f"account.{r['customer_id']}.amount_disputed" not in BLANK.findall(acting):
            errors.append(f"K5: '{r['customer_name']}' has a dispute, so state "
                          f"{{{{account.{r['customer_id']}.amount_disputed}}}}")
    gaps = BLANK.findall(sections.get("Data gaps", ""))
    for k in facts:
        if k.endswith((".undated.amount", ".undated.dso_moved")) and k not in gaps:
            errors.append(f"K5: 'Data gaps' must state {{{{{k}}}}}")

    if ledger.result(a)["status"] != "MATCHES" and "ledger.compared" not in gaps:
        errors.append("K5: total AR has not been tied to the general ledger, so 'Data gaps' must say: "
                      "The general ledger balance {{ledger.compared}} total AR")

    if re.search(r"https?:|www\.|\S@\S|[<>]|\]\(", body):
        errors.append("K6: links, email addresses and HTML are not allowed")
    return errors


def fill(text: str, a: dict) -> str:
    """The finished commentary, without the header. Only call this on a draft that passed."""
    facts = F.build(a)
    return BLANK.sub(lambda m: facts[m[1]], split_draft(text)[1]) + "\n"
