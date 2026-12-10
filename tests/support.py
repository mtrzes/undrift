"""The only shared test module: it puts the engine's script directory on sys.path and exposes what tests import."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORTS = ROOT / "tests" / "fixtures" / "exports"
SCRIPTS = ROOT / "plugins" / "undrift" / "scripts"
UNDRIFT = SCRIPTS / "undrift.py"
sys.path.insert(0, str(SCRIPTS))
import blocks  # noqa: E402  (the engine's modules, found through its script directory)
import register  # noqa: E402

# A register that prepare accepts: the example of ARCHITECTURE section 4, with its omitted section filled in.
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

__all__ = ["EXPORTS", "REGISTER", "UNDRIFT", "blocks", "register"]
