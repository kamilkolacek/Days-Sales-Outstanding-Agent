"""Draw analysis.json as one self-contained HTML page.

This file does no finance math. Every number shown is read from the analysis; the
only arithmetic here is where to place a bar or a dot. The page loads nothing from
the internet, so it can be opened offline or attached to an email by a person."""
from __future__ import annotations

import re
from datetime import date, datetime
from html import escape
from math import ceil, floor

from . import ledger

MINUS = "\u2212"


# ------------------------------------------------------------ formatting -----
def _money(x: float) -> str:
    return f"${x:,.0f}"


def _num(x: float | None, suffix: str = "") -> str:
    return "n/a" if x is None else f"{x:.1f}{suffix}"


def _signed(x: float | None, places: int = 2) -> str:
    if x is None:
        return "n/a"
    sign = "+" if x > 0 else MINUS if x < 0 else ""
    return f"{sign}{abs(x):.{places}f}"


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def _month(iso: str) -> str:
    return f"{date.fromisoformat(iso):%b}"


def _table(head: list[str], rows: list[list[str]]) -> str:
    """Every chart has the same figures in a table underneath it."""
    th = "".join(f"<th scope='col'>{escape(h)}</th>" for h in head)
    body = "".join("<tr>" + f"<th scope='row'>{escape(r[0])}</th>"
                   + "".join(f"<td>{escape(c)}</td>" for c in r[1:]) + "</tr>" for r in rows)
    return f"<div class='scroll'><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>"


def _details(head: list[str], rows: list[list[str]]) -> str:
    return f"<details><summary>Show as a table</summary>{_table(head, rows)}</details>"


# --------------------------------------------------------- four headlines ----
def _tile(label: str, value: str, change: float | None, unit: str, since: str,
          up_is_good: bool | None, note: str) -> str:
    if change is None:
        delta = "<span class='delta'>No comparison available</span>"
    elif change == 0:
        delta = f"<span class='delta'>No change since {_day(since)}</span>"
    else:
        tone = "" if up_is_good is None else " good" if (change > 0) == up_is_good else " bad"
        arrow = "\u25b2" if change > 0 else "\u25bc"
        delta = (f"<span class='delta{tone}'>{arrow} {_signed(change, 1)} {unit}</span> "
                 f"<span class='muted'>since {_day(since)}</span>")
    return (f"<div class='card tile'><div class='label'>{label}</div><div class='value'>{value}</div>"
            f"<div class='small'>{delta}</div><div class='small muted'>{note}</div></div>")


def _approval(stamp: dict | None) -> str:
    if not stamp:
        return "Draft for controller review. Not yet approved."
    at = datetime.fromisoformat(stamp["at"])
    return (f"Approved by {escape(stamp['by'])} ({escape(stamp['role'].replace('_', ' '))}) on "
            f"{at:%b} {at.day}, {at.year} at {at:%H:%M} UTC.")


def _commentary(text: str) -> str:
    """Claude's checked commentary. Handles headings, bullets, bold and paragraphs."""
    out, bullets = [], []

    def close() -> None:
        if bullets:
            out.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
            bullets.clear()

    for block in re.split(r"\n\s*\n|\n(?=[-#])", text.strip()):
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(" ".join(block.split())))
        if line.startswith("- "):
            bullets.append(line[2:])
            continue
        close()
        out.append(f"<h3>{line.lstrip('# ')}</h3>" if line.startswith("#") else f"<p>{line}</p>")
    close()
    return ("<section class='card words'><h2>Commentary</h2><p class='sub'>Written by Claude, with every "
            f"number filled in by Python.</p><div class='cols'>{''.join(out)}</div></section>")


def _headlines(a: dict) -> str:
    p, c = a["portfolio"], a["change_since_last_month"]
    s = c["since"]
    return "<section class='tiles' aria-label='Headline numbers'>" + "".join([
        _tile("DSO", _num(p["dso"]), c["dso"], "days", s, False, "How long cash takes to arrive"),
        _tile("Best Possible DSO", _num(p["best_possible_dso"]), c["best_possible_dso"], "days", s, None,
              "DSO if nothing were past due"),
        _tile("Average Days Delinquent", _num(p["average_days_delinquent"]), c["average_days_delinquent"],
              "days", s, False, "DSO caused by lateness"),
        _tile("Collection Effectiveness", _num(p["collection_effectiveness_index"], "%"),
              c["collection_effectiveness_index"], "points", s, True, "Share of collectible AR collected"),
    ]) + "</section>"


# --------------------------------------------------------- general ledger ----
def _ledger(a: dict) -> str:
    status = ledger.result(a)["status"]
    icon, tone = {"MATCHES": ("\u2713", "good"), "DIFFERS": ("!", "bad")}.get(status, ("?", "muted"))
    return (f"<section class='card ledger {tone}'><b aria-hidden='true'>{icon}</b><div>"
            f"<h2>{ledger.headline(a)}</h2><p class='sub'>{ledger.detail(a)}</p></div></section>")


# ------------------------------------------------------------------ trend ----
def _trend(a: dict) -> str:
    pts = [t for t in a["trend"] if t["dso"] is not None]
    head = ["Month-end", "DSO", "Best Possible DSO", "Average Days Delinquent",
            "Collection Effectiveness", "Total AR"]
    table = _details(head, [[_day(t["period_end"]), _num(t["dso"]), _num(t["best_possible_dso"]),
                             _num(t["average_days_delinquent"]),
                             _num(t["collection_effectiveness_index"], "%"), _money(t["total_ar"])]
                            for t in a["trend"]])
    title = "<h2>DSO trend</h2><p class='sub'>Days at each month-end. The shaded gap is lateness.</p>"
    if len(pts) < 2:
        return f"<section class='card'>{title}<p>Not enough history to draw a trend.</p>{table}</section>"

    top = max(20, ceil(max(t["dso"] for t in pts) / 20) * 20)
    step = 20 if top <= 100 else ceil(top / 100) * 20
    xs = [i * 100 / (len(pts) - 1) for i in range(len(pts))]

    def y(v: float) -> float:
        return 100 - v / top * 100

    def line(key: str) -> str:
        return " ".join(f"{x:.2f},{y(t[key]):.2f}" for x, t in zip(xs, pts))

    back = " ".join(reversed(line("best_possible_dso").split()))
    grid = "".join(f"<div class='grid' style='top:{y(v):.2f}%'><span class='tick'>{v}</span></div>"
                   for v in range(0, top + 1, step))
    dots = "".join(f"<i class='dot {cls}' style='left:{x:.2f}%;top:{y(t[k]):.2f}%'></i>"
                   for k, cls in (("dso", "s1"), ("best_possible_dso", "s2")) for x, t in zip(xs, pts))
    half = 50 / (len(pts) - 1)
    hits = "".join(
        f"<div class='hit' tabindex='0' role='img' style='left:{x - half:.2f}%;width:{2 * half:.2f}%' "
        + _tip(_day(t["period_end"]), [("DSO", _num(t["dso"])), ("Best possible", _num(t["best_possible_dso"])),
                                       ("Lateness", _num(t["average_days_delinquent"]))])
        + "><b></b></div>" for x, t in zip(xs, pts))
    months = "".join(f"<span style='left:{x:.2f}%'>{_month(t['period_end'])}</span>" for x, t in zip(xs, pts))
    last = pts[-1]
    ends = "".join(f"<span class='end' style='top:{y(last[k]):.2f}%'>{name}<br><b>{_num(last[k])}</b></span>"
                   for k, name in (("dso", "DSO"), ("best_possible_dso", "Best possible")))
    return f"""<section class='card'>{title}
<div class='trend'><div class='plot'>{grid}
<svg viewBox='0 0 100 100' preserveAspectRatio='none' aria-hidden='true'>
<polygon class='gap' points='{line("dso")} {back}'/>
<polyline class='l1' points='{line("dso")}'/><polyline class='l2' points='{line("best_possible_dso")}'/></svg>
{dots}{ends}{hits}<div class='months'>{months}</div></div></div>{table}</section>"""


def _tip(title: str, rows: list[tuple[str, str]]) -> str:
    text = "|".join([title] + [f"{v}~{k}" for k, v in rows])
    label = title + ": " + ", ".join(f"{k} {v}" for k, v in rows)
    return f"data-tip=\"{escape(text)}\" aria-label=\"{escape(label)}\""


# ----------------------------------------------------------------- bridge ----
def _bridge(b: dict) -> str:
    rows = b["steps"]
    points = [0.0] + [r["to"] for r in rows]
    lo, hi = min(points), max(points)
    span = (hi - lo) or 1.0

    def x(v: float) -> float:
        return (v - lo) / span * 100

    def bar(label: str, start: float, end: float, days: float, cls: str, tip: list) -> str:
        left, right = sorted((x(start), x(end)))
        return (f"<div class='row' tabindex='0' role='img' {_tip(label, tip)}>"
                f"<span class='name'>{escape(label)}</span><span class='track'>"
                f"<i class='zero' style='left:{x(0):.2f}%'></i>"
                f"<i class='bar {cls}' style='left:{left:.2f}%;width:{right - left:.2f}%'></i></span>"
                f"<span class='amount'>{_signed(days)}</span></div>")

    out = []
    for r in rows:
        tip = [("days of DSO", _signed(r["days"]))]
        if "days_past_due_ar" in r:
            tip += [("from past-due AR", _signed(r["days_past_due_ar"])),
                    ("from AR not due yet", _signed(r["days_not_yet_due_ar"]))]
        cls = "up" if r["days"] > 0 else "down" if r["days"] < 0 else "none"
        out.append(bar(r["label"], r["from"], r["to"], r["days"], cls, tip))
    out.append(bar("Total change", 0.0, b["change"], b["change"], "total",
                   [("days of DSO", _signed(b["change"]))]).replace("class='row'", "class='row sum'"))

    note = ""
    u = b["undated_payments"]
    if u:
        who = "; ".join(f"{escape(names)}: {_signed(c['days_if_received_later'])} instead of "
                        f"{_signed(c['days'])}" for c in u["customers"]
                        for names in [next(k["customer_name"] for k in b["customers"]
                                           if k["customer_id"] == c["customer_id"])])
        note = (f"<p class='note'><b>Data gap:</b> {_money(u['amount'])} of partial payments have no date. "
                f"If they arrived after {_day(b['period_start'])}, the total change is "
                f"{_signed(u['change_if_received_later'])} days ({who}).</p>")
    table = _details(["Driver", "Days of DSO", "From past-due AR", "From AR not due yet"],
                     [["Sales volume", _signed(b["sales_volume"]), "", ""]]
                     + [[c["customer_name"], _signed(c["days"]), _signed(c["days_past_due_ar"]),
                         _signed(c["days_not_yet_due_ar"])] for c in b["customers"]]
                     + ([["Rounding", _signed(b["rounding"]), "", ""]] if b["rounding"] else [])
                     + [["Total change", _signed(b["change"]), "", ""]])
    return (f"<div><h3>Since {_day(b['period_start'])}</h3>"
            f"<p class='sub'>DSO went from {b['opening_dso']:.2f} to {b['closing_dso']:.2f} days</p>"
            f"<div class='bars'>{''.join(out)}</div>{note}{table}</div>")


def _bridges(a: dict) -> str:
    body = "".join(_bridge(b) for b in a["bridges"]) or "<p>Not available: a period has no sales.</p>"
    return ("<section class='card'><h2>Why DSO moved</h2><p class='sub'>Days added or removed by sales "
            "volume and by each customer's AR. The two charts use different scales.</p>"
            "<p class='legend'><i class='key up'></i>Raises DSO <i class='key down'></i>Lowers DSO "
            f"<i class='key total'></i>Total change</p><div class='two'>{body}</div></section>")


# ------------------------------------------------------------------ aging ----
def _aging(a: dict) -> str:
    p = a["portfolio"]
    names = {"current": "Not due yet"}
    rows = [(names.get(k, f"{k} days late"), v) for k, v in p["aging"].items()]
    top = max(v for _, v in rows) or 1
    bars = "".join(f"<div class='row wide' tabindex='0' role='img' {_tip(n, [('open AR', _money(v))])}>"
                   f"<span class='name'>{escape(n)}</span><span class='track'>"
                   f"<i class='bar one' style='left:0;width:{v / top * 100:.2f}%'></i></span>"
                   f"<span class='amount'>{_money(v)}</span></div>" for n, v in rows)
    return (f"<section class='card'><h2>AR aging</h2><p class='sub'>{_money(p['past_due'])} of "
            f"{_money(p['total_ar'])} is past due ({p['pct_past_due']:.0%})</p><div class='bars'>{bars}</div>"
            + _details(["Age", "Open AR"], [[n, _money(v)] for n, v in rows]
                       + [["Total", _money(p["total_ar"])]]) + "</section>")


# --------------------------------------------------------------- accounts ----
def _accounts(a: dict) -> str:
    n = a["policy"]["TOP_ACCOUNTS"]
    rows = a["past_due_accounts"][:n]
    title = "<h2>Accounts to act on</h2>"
    if not rows:
        return f"<section class='card'>{title}<p>No account is past due.</p></section>"
    table = _table(["Account", "Past due", "Days of DSO", "DSO change since last month", "Oldest item",
                    "Disputed amount", "Owner"],
                   [[r["customer_name"], _money(r["past_due"]),
                     "n/a" if r["dso_days"] is None else f"{r['dso_days']:.2f}",
                     _signed(r["dso_change_since_last_month"]), f"{r['oldest_days_past_due']} day{'' if r['oldest_days_past_due'] == 1 else 's'} late",
                     _money(sum(d["disputed_amount"] for d in r["disputes"])) if r["disputes"] else "None",
                     r["account_owner"]] for r in rows])
    return (f"<section class='card'>{title}<p class='sub'>The largest past-due balances, holding "
            f"{a['top_accounts_share']:.0%} of all past-due AR. Days of DSO is how far DSO would fall if the "
            f"balance were collected.</p>{table}</section>")


CSS = """
:root{color-scheme:light;--page:#f9f9f9;--card:#fff;--ink:#191919;--ink2:#666;--line:#e7e7e7;--axis:#c2c2c2;
--s1:#257de0;--s2:#00b894;--up:#ec4647;--down:#257de0;--good:#006c10;--bad:#b3261e;--total:#666}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--card:#191919;--ink:#efefef;
--ink2:#9c9c9c;--line:#303030;--axis:#474747;--s1:#338ced;--s2:#00a888;--up:#eb6263;--down:#338ced;
--good:#53c556;--bad:#f08a8a;--total:#9c9c9c}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1120px;margin:0 auto;padding:32px 20px 48px;display:grid;gap:16px}
h1{font-size:24px;margin:0}h2{font-size:17px;margin:0}h3{font-size:15px;margin:0}
p{margin:0}.sub,.muted{color:var(--ink2)}.sub{font-size:13px;margin-top:2px}.small{font-size:13px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;min-width:0}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.tile .value{font-size:40px;font-weight:600;line-height:1.2}
.delta{font-weight:600}.good{color:var(--good)}.bad{color:var(--bad)}
.ledger{display:flex;gap:14px;align-items:center;padding:14px 20px;border-left:4px solid currentColor}
.ledger>b{font-size:20px}.ledger h2{font-size:15px;color:var(--ink)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:36px;margin-top:16px}.two>div{min-width:0}
.trend{padding:20px 96px 28px 26px}.plot{position:relative;height:210px}
.plot svg{position:absolute;inset:0;width:100%;height:100%}
.gap{fill:var(--s1);opacity:.1}
.l1,.l2{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}
.l1{stroke:var(--s1)}.l2{stroke:var(--s2)}
.dot{position:absolute;width:12px;height:12px;margin:-6px;border-radius:50%;border:2px solid var(--card)}
.dot.s1{background:var(--s1)}.dot.s2{background:var(--s2)}
.grid{position:absolute;left:0;right:0;border-top:1px solid var(--line)}
.tick{position:absolute;right:100%;margin-right:8px;transform:translateY(-50%);font-size:12px;color:var(--ink2);
font-variant-numeric:tabular-nums}
.end{position:absolute;left:100%;margin-left:12px;transform:translateY(-50%);font-size:12px;line-height:1.3;
white-space:nowrap;color:var(--ink2)}.end b{color:var(--ink);font-size:14px}
.months span{position:absolute;top:100%;margin-top:8px;transform:translateX(-50%);font-size:12px;color:var(--ink2)}
.hit{position:absolute;top:0;bottom:0}.hit b{position:absolute;left:50%;top:0;bottom:0;border-left:1px solid var(--axis);
opacity:0}.hit:hover b,.hit:focus b{opacity:1}
.bars{margin-top:12px}
.row{display:grid;grid-template-columns:minmax(96px,170px) 1fr 58px;gap:10px;align-items:center;min-height:30px;
border-radius:4px;font-size:13px}.row.wide{grid-template-columns:104px 1fr 84px}
.row:hover,.row:focus,.hit:focus{background:color-mix(in srgb,var(--ink) 5%,transparent)}
.row.sum{border-top:1px solid var(--axis);border-radius:0;font-weight:600}
.track{position:relative;height:16px}.amount{text-align:right;font-variant-numeric:tabular-nums}
.bar{position:absolute;top:0;height:16px;min-width:2px;border-radius:0 4px 4px 0}
.zero{position:absolute;top:-7px;bottom:-7px;border-left:1px solid var(--axis)}
.up{background:var(--up)}.down{background:var(--down);border-radius:4px 0 0 4px}.total{background:var(--total)}.none{display:none}
.one{background:var(--s1)}
.legend{font-size:13px;color:var(--ink2);margin-top:10px}
.key{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 5px 0 12px}.key:first-child{margin-left:0}
.note{font-size:13px;margin-top:12px;padding-left:12px;border-left:3px solid var(--axis)}
.words h3{margin-top:16px}.cols{columns:2 400px;column-gap:36px;margin-top:12px}.cols>:first-child{margin-top:0}
.cols h3{break-after:avoid}.cols li{break-inside:avoid}.cols p,.words ul{margin:4px 0 0}
.words ul{padding-left:20px}.words li{margin-top:4px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px;margin-top:12px}
th,td{padding:7px 12px 7px 0;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap;
font-variant-numeric:tabular-nums}th:first-child{text-align:left}thead th{color:var(--ink2);font-weight:500}
tbody th{font-weight:500}th:last-child,td:last-child{padding-right:0}
details{margin-top:14px;font-size:13px}summary{cursor:pointer;color:var(--ink2)}
footer{font-size:12px;color:var(--ink2)}
#tip{position:fixed;display:none;pointer-events:none;background:var(--card);border:1px solid var(--axis);
border-radius:8px;padding:8px 12px;font-size:13px;box-shadow:0 4px 14px rgba(0,0,0,.15);z-index:9}
#tip div{color:var(--ink2)}#tip b{color:var(--ink)}
:focus-visible{outline:2px solid var(--s1);outline-offset:1px}
@media (max-width:860px){.tiles{grid-template-columns:1fr 1fr}.pair,.two{grid-template-columns:1fr}}
@media (max-width:460px){.tiles{gap:10px}.tile{padding:14px}.tile .value{font-size:32px}.card{padding:16px}}
@media print{body{background:#fff}.card{break-inside:avoid}details{display:none}}
"""

JS = """
const tip=document.getElementById('tip');
function show(el,x,y){const [title,...rows]=el.dataset.tip.split('|');tip.replaceChildren();
const h=document.createElement('div');h.textContent=title;tip.append(h);
for(const r of rows){const [v,k]=r.split('~');const d=document.createElement('div');
const b=document.createElement('b');b.textContent=v;d.append(b,' '+k);tip.append(d)}
tip.style.display='block';const w=tip.offsetWidth,t=tip.offsetHeight;
tip.style.left=Math.max(8,Math.min(x+14,innerWidth-w-8))+'px';
tip.style.top=Math.max(8,Math.min(y+14,innerHeight-t-8))+'px'}
for(const el of document.querySelectorAll('[data-tip]')){
el.addEventListener('pointermove',e=>show(el,e.clientX,e.clientY));
el.addEventListener('focus',()=>{const r=el.getBoundingClientRect();show(el,r.left+r.width/2,r.top+r.height/2)});
for(const e of ['pointerleave','blur'])el.addEventListener(e,()=>tip.style.display='none')}
"""


def render(a: dict, commentary: str | None = None, approval: dict | None = None) -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DSO dashboard, {_day(a['as_of'])}</title><style>{CSS}</style></head><body><main>
<header><h1>Lumina Streaming Co. DSO dashboard</h1>
<p class="muted">As of {_day(a['as_of'])}. {_approval(approval)} Synthetic data.</p></header>
{_headlines(a)}
{_ledger(a)}
{_commentary(commentary) if commentary else ''}
{_bridges(a)}
<div class="pair">{_trend(a)}{_aging(a)}</div>
{_accounts(a)}
<footer>DSO, Best Possible DSO and Collection Effectiveness use a {a['policy']['WINDOW_DAYS']}-day window.
Every figure comes from analysis.json, run {escape(a['run_id'])}.</footer>
</main><div id="tip" role="status"></div><script>{JS}</script></body></html>
"""
