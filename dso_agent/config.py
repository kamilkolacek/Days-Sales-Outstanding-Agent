"""Metric settings. Every threshold the engine uses lives here, so a controller
can review (and change) the definitions in one place."""

# --- Aging buckets: (label, min days past due, max days past due) -------------
# Same buckets as collections-agent.
BUCKETS = [
    ("current", None, 0),
    ("1-30", 1, 30),
    ("31-60", 31, 60),
    ("61-90", 61, 90),
    ("90+", 91, None),
]

# --- Windows --------------------------------------------------------------------
# One window for DSO, Best Possible DSO and the Collection Effectiveness Index, so
# the headline numbers describe the same 90 days. Matches collections-agent.
WINDOW_DAYS = 90
TREND_MONTHS = 6

# --- DSO change bridge ------------------------------------------------------------
# Compare the as-of date with the month-end this many months earlier.
# 1 = what changed since last month; 5 = the whole six-month trend.
BRIDGE_MONTHS_BACK = [1, 5]
BRIDGE_TOP_CUSTOMERS = 5        # customers named in the bridge; the rest are grouped

# --- Accounts to act on -------------------------------------------------------------
# Ranked by past-due balance. This is not a risk score: collections-agent owns that.
TOP_ACCOUNTS = 5

# --- Approval -------------------------------------------------------------------------
# Only these people may approve a run (name -> role). Editing this list changes the
# policy_hash saved with every run. Sam Rivera is a made-up example.
APPROVERS = {
    "Kamil Kolacek": "controller",
    "Sam Rivera": "controller",
}
