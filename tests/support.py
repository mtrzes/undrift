"""The only shared test module: it puts the engine's script directory on sys.path and exposes what tests import."""

import resource
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORTS = ROOT / "tests" / "fixtures" / "exports"
SCRIPTS = ROOT / "plugins" / "undrift" / "scripts"
UNDRIFT = SCRIPTS / "undrift.py"


def bounded():
    """Run in each engine subprocess before the engine starts: the kernel stops it after 10 s of CPU (a run takes well
    under one), so a hung run (a mutant that loops) fails its test, and dies even when an outer harness kills pytest."""
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))


sys.path.insert(0, str(SCRIPTS))
import blocks  # noqa: E402  (the engine's modules, found through its script directory)
import checks  # noqa: E402
import register  # noqa: E402
import selftest  # noqa: E402

# A register that prepare accepts: the complete register that references/register-schema.md prints.
REGISTER = r"""
schema_version = 1
documents = ["plan", "summary"]
date_order = "dmy"
months = [
  ["january", "jan"], ["february", "feb"], ["march", "mar"], ["april", "apr"], ["may"], ["june", "jun"],
  ["july", "jul"], ["august", "aug"], ["september", "sep"], ["october", "oct"], ["november", "nov"],
  ["december", "dec"],
]

[[section]]
id = "open-questions"
doc = "plan"
heading = "Open questions"

[[section]]
id = "assumptions"
doc = "plan"
heading = "Working assumptions"

[[section]]
id = "review-findings"
doc = "plan"
heading = "Review findings"

[[list]]
id = "questions"
section = "open-questions"
kind = "ordered"
items = [
  { id = 1, key = "refund window" },
  { id = 2, key = "cut-over date", status = "answered", value = "2026-11-03" },
]
[list.marker]
status = "answered"
phrase = "Answered {date}:"
match = [{ text = "Answered 2026-11-03: the 14th.", captures = "2026-11-03" }]

[[list]]
id = "findings"
section = "review-findings"
kind = "labelled"
items = [{ id = "F1", key = "duplicate webhook" }, { id = "F2", key = "retry budget" }]
[list.label]
regex = '^(F\d+)\.'
match = [{ text = "F3. Retries are unbounded", captures = "F3" }]
reject = ["Figure 3. Retries"]

[[list]]
id = "decisions"
section = "assumptions"
kind = "keyed"
shape = "item"
items = [
  { id = "single-provider", key = "one payment provider", status = "decided", value = "2026-12-01" },
  { id = "soft-launch", key = "launch to ten percent" },
]
[list.marker]
status = "decided"
phrase = "(decided {date})"
match = [{ text = "One payment provider only (decided 2026-12-01).", captures = "2026-12-01" }]

[[reference]]
id = "cites-question"
list = "questions"
phrase = "question {id}"
match = [{ text = "see question 2 above", captures = "2" }]

[[fact]]
id = "payment-deadline"
value = "30"
in = { plan = 2, summary = 1 }
[[fact.pattern]]
phrase = "within {value} days"
match = [{ text = "Invoices are paid within 30 days.", captures = "30" }]
[[fact.pattern]]
regex = 'deadline of (\d+) days'
match = [{ text = "a deadline of 30 days", captures = "30" }]
reject = ["a deadline of several days"]

[[fact]]
id = "old-provider-name"
retired = true
[[fact.pattern]]
phrase = "Acme Pay"
match = [{ text = "through the Acme Pay gateway" }]

[[copy]]
id = "ticket"
of = "plan"
section = "open-questions"
[[copy.rule]]
regex = '\\([_*#])'
replace = '\1'
match = [{ text = 'snake\_case', gives = "snake_case" }]
"""

# A dependent (R54), added to REGISTER where a test needs one: a sentence of the plan that holds only while finding F1
# and the payment deadline stand. It states no value, so its pattern captures nothing.
DEPENDENT = """
[[fact]]
id = "refunds-first"
rests_on = ["findings.F1", "payment-deadline"]
in = { plan = 1 }
[[fact.pattern]]
phrase = "Refunds are affected first"
match = [{ text = "Refunds are affected first, see question 1." }]
"""

# The clean set (R37): two documents and one copy that agree with REGISTER in every entry, so no check reports anything.
PLAN = """\
# Checkout migration plan

## Terms

Invoices are paid within 30 days of receipt. The cut-over itself is tracked as question 2.

## Open questions

1. What is the refund window for billing_v2 customers?
2. When is the cut-over date?
   Answered 2026-11-03: the weekend of the 14th.

## Working assumptions

- One payment provider only (decided 2026-12-01).
- We launch to ten percent of customers first.

## Review findings

### F1. Duplicate webhook deliveries

The provider may deliver one event twice. Refunds are affected first, see question 1.

### F2. Retry budget is unbounded

Retries must stop before the contract's deadline of 30 days has passed.
"""
SUMMARY = """\
# Checkout migration summary

The plan keeps a single provider and pays invoices within **30** days.

Two points are still tracked: question 1 on refunds, and question 2, which now has its date.
"""
# The copy of the plan's open-questions section, heading included, as a tracker stores it: one underscore escaped.
TICKET = """\
## Open questions

1. What is the refund window for billing\\_v2 customers?
2. When is the cut-over date?
   Answered 2026-11-03: the weekend of the 14th.
"""
TEXTS = {"plan": PLAN, "summary": SUMMARY, "ticket": TICKET}


def prepared():
    return register.prepare(tomllib.loads(REGISTER))


# The clean set parsed, after at most one edit per document: docs(plan=("within 30 days", "within 14 days")).
def docs(**edits):
    texts = dict(TEXTS)
    for alias, (old, new) in edits.items():
        assert texts[alias].count(old) == 1, f"the edit must change exactly one place in {alias}"
        texts[alias] = texts[alias].replace(old, new)
    return {alias: blocks.parse(text) for alias, text in texts.items()}


__all__ = [
    "DEPENDENT",
    "EXPORTS",
    "REGISTER",
    "TEXTS",
    "UNDRIFT",
    "blocks",
    "checks",
    "docs",
    "prepared",
    "register",
    "selftest",
]
