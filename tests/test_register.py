import tomllib

import pytest
from support import REGISTER, register

SOURCE = "a source names one document or copy, once, with a path or an at"
DMY = {"date_order": "dmy"}
MDY = {"date_order": "mdy"}
MONTHS = {"months": tomllib.loads(REGISTER)["months"]}
DOTTED = {"months": [[word.replace("nov", "nov.") for word in words] for words in MONTHS["months"]]}


def refused(edit):
    raw = tomllib.loads(REGISTER)
    edit(raw)
    with pytest.raises(register.ConfigError) as caught:
        register.prepare(raw)
    return str(caught.value)


# Each row: one edit to the accepted register, and the one message it is refused with.
REFUSALS = [
    ("schema version", lambda r: r.update(schema_version=2), "schema_version must be 1"),
    ("date order", lambda r: r.update(date_order="ymd"), 'date_order must be "dmy" or "mdy"'),
    ("eleven months", lambda r: r["months"].pop(), "months must hold 12 lists of month words"),
    (
        "months as words, not lists",
        lambda r: r.update(months=[words[0] for words in r["months"]]),
        "months must hold 12 lists of month words",
    ),
    ("id shared across tables", lambda r: r["fact"][1].update(id="plan"), "plan: id used twice in the register"),
    ("id as a number", lambda r: r["copy"][0].update(id=12), "12: a document alias or an id must be a string"),
    (
        "list id shared with a section",
        lambda r: r["list"][0].update(id="open-questions"),
        "open-questions: id used twice in the register",
    ),
    (
        "reference id shared with a fact",
        lambda r: r["reference"][0].update(id="payment-deadline"),
        "payment-deadline: id used twice in the register",
    ),
    ("entry without id", lambda r: r["copy"][0].pop("id"), "a [[copy]] entry: missing id"),
    (
        "section in a copy",
        lambda r: r["section"][0].update(doc="ticket"),
        'open-questions: doc "ticket" is not a registered document',
    ),
    ("section without heading", lambda r: r["section"][0].pop("heading"), "open-questions: missing heading"),
    (
        "section heading not a string",
        lambda r: r["section"][0].update(heading=2026),
        "open-questions: heading must be a string",
    ),
    (
        "list in a document",
        lambda r: r["list"][0].update(section="plan"),
        'questions: section "plan" is not a registered section',
    ),
    (
        "list kind",
        lambda r: r["list"][0].update(kind="numbered"),
        "questions: kind must be one of ordered, labelled, keyed",
    ),
    ("labelled list without label", lambda r: r["list"][1].pop("label"), "findings: missing label"),
    (
        "keyed list shape",
        lambda r: r["list"][2].update(shape="table"),
        "decisions: shape must be one of item, heading, row, para",
    ),
    (
        "item id twice",
        lambda r: r["list"][0]["items"].append({"id": 1, "key": "x"}),
        "questions.1: id used twice in the list",
    ),
    ("item without key", lambda r: r["list"][1]["items"][0].pop("key"), "findings.F1: missing key"),
    (
        "key phrase with a placeholder",
        lambda r: r["list"][2]["items"][1].update(key="launch to {value} percent"),
        "decisions.soft-launch: a key phrase holds no placeholder",
    ),
    (
        "status on a list without marker",
        lambda r: r["list"][1]["items"][0].update(status="fixed"),
        'findings.F1: status "fixed" needs a [list.marker] with that status',
    ),
    (
        "status the marker does not mark",
        lambda r: r["list"][0]["items"][1].update(status="closed"),
        'questions.2: status "closed" needs a [list.marker] with that status',
    ),
    (
        "item value without status",
        lambda r: r["list"][1]["items"][0].update(value="2026-11-03"),
        'findings.F1: value "2026-11-03" needs a status and a capturing marker',
    ),
    (
        "item value with a marker that captures nothing",
        lambda r: r["list"][0]["marker"].update(phrase="Answered:", match=[{"text": "Answered: the 14th."}]),
        'questions.2: value "2026-11-03" needs a status and a capturing marker',
    ),
    (
        "item date not ISO",
        lambda r: r["list"][2]["items"][0].update(value="1.12.2026"),
        'decisions.single-provider: value "1.12.2026" is compared with a {date} capture, so it must be YYYY-MM-DD',
    ),
    (
        "reference to a section",
        lambda r: r["reference"][0].update(list="open-questions"),
        'cites-question: list "open-questions" is not a registered list',
    ),
    (
        "fact minimum in a copy",
        lambda r: r["fact"][0]["in"].update(ticket=1),
        "payment-deadline: in names an alias that is not a document",
    ),
    (
        "fact minimums as a list",
        lambda r: r["fact"][0].update({"in": ["plan", "summary"]}),
        "payment-deadline: in must be a table of document alias and minimum, such as { plan = 2 }",
    ),
    (
        "negative fact minimum",
        lambda r: r["fact"][0]["in"].update(plan=-1),
        "payment-deadline: in must be a table of document alias and minimum, such as { plan = 2 }",
    ),
    (
        "boolean fact minimum",
        lambda r: r["fact"][0]["in"].update(plan=True),
        "payment-deadline: in must be a table of document alias and minimum, such as { plan = 2 }",
    ),
    ("fact without value", lambda r: r["fact"][0].pop("value"), "payment-deadline: missing value"),
    (
        "fact date not ISO",
        lambda r: r["fact"][0].update(
            value="3.11.2026",
            pattern=[{"phrase": "due {date}", "match": [{"text": "due 3.11.2026", "captures": "2026-11-03"}]}],
        ),
        'payment-deadline: value "3.11.2026" is compared with a {date} capture, so it must be YYYY-MM-DD',
    ),
    ("copy of a copy", lambda r: r["copy"][0].update(of="ticket"), 'ticket: of "ticket" is not a registered document'),
    (
        "copy section of another document",
        lambda r: r["copy"][0].update(of="summary"),
        'ticket: section "open-questions" is not a section of "summary"',
    ),
    (
        "phrase and regex",
        lambda r: r["reference"][0].update(regex="x"),
        "cites-question: a pattern has a phrase or a regex, not both or neither",
    ),
    (
        "two placeholders",
        lambda r: r["reference"][0].update(phrase="question {id} of {value}"),
        'cites-question: "question {id} of {value}" captures 2 values; it needs exactly one',
    ),
    (
        "label without a group",
        lambda r: r["list"][1]["label"].update(regex=r"^F\d+\."),
        'findings: "^F\\d+\\." captures 0 values; it needs exactly one',
    ),
    (
        "fact pattern without a placeholder",
        lambda r: r["fact"][0]["pattern"][0].update(phrase="within 30 days", match=[{"text": "within 30 days"}]),
        'payment-deadline: "within 30 days" captures 0 values; it needs exactly one',
    ),
    (
        "retired wording with two groups",
        lambda r: r["fact"][1]["pattern"][0].update(phrase="{id} {value}"),
        'old-provider-name: "{id} {value}" captures 2 values; it needs at most one',
    ),
    (
        "regex without reject",
        lambda r: r["fact"][0]["pattern"][1].pop("reject"),
        'payment-deadline: "deadline of (\\d+) days" is a regex, so it needs a reject example',
    ),
    (
        "fact pattern without captures",
        lambda r: r["fact"][0]["pattern"][0]["match"][0].pop("captures"),
        'payment-deadline: "within {value} days" needs a match example with the value it captures',
    ),
    (
        "pattern with no capture and no examples",
        lambda r: r["fact"][1]["pattern"][0].pop("match"),
        'old-provider-name: "Acme Pay" needs a match example',
    ),
    (
        "match example that does not match",
        lambda r: r["reference"][0]["match"][0].update(text="see questions 2"),
        'cites-question: "question {id}" does not match "see questions 2"',
    ),
    (
        "{id} example with a labelled id",
        lambda r: r["reference"][0].update(phrase="finding {id}", match=[{"text": "see finding F3", "captures": "F3"}]),
        'cites-question: "finding {id}" does not match "see finding F3"',
    ),
    (
        "wrong capture",
        lambda r: r["fact"][0]["pattern"][0]["match"][0].update(captures="14"),
        'payment-deadline: "within {value} days" captures "30" in "Invoices are paid within 30 days."',
    ),
    (
        "pattern without a group captures its whole match",
        lambda r: r["fact"][1]["pattern"][0]["match"][0].update(captures="Acme"),
        'old-provider-name: "Acme Pay" captures "Acme Pay" in "through the Acme Pay gateway"',
    ),
    (
        "reject example that matches",
        lambda r: r["list"][1]["label"]["reject"].append("F4. Real"),
        'findings: "^(F\\d+)\\." matches the reject example "F4. Real"',
    ),
    (
        "rule example that gives something else",
        lambda r: r["copy"][0]["rule"][0]["match"][0].update(gives="snake case"),
        'ticket: "\\\\([_*#])" turns "snake\\_case" into "snake_case"',
    ),
    (
        "reject as one string",
        lambda r: r["list"][1]["label"].update(reject="F4. Real"),
        'findings: "^(F\\d+)\\." needs match and reject as lists of examples',
    ),
    (
        "match as one table",
        lambda r: r["reference"][0].update(match={"text": "see question 2", "captures": "2"}),
        'cites-question: "question {id}" needs match and reject as lists of examples',
    ),
    (
        "reject on a copy rule",
        lambda r: r["copy"][0]["rule"][0].update(reject=["snake_case"]),
        'ticket: "\\\\([_*#])" is a copy rule, which takes no reject examples',
    ),
    ("rule without replace", lambda r: r["copy"][0]["rule"][0].pop("replace"), "ticket: missing replace"),
    (
        "rule with a phrase and no regex",
        lambda r: r["copy"][0].update(rule=[{"phrase": "x", "replace": "y", "match": [{"text": "x", "gives": "y"}]}]),
        "ticket: missing regex",
    ),
    (
        "invalid regex",
        lambda r: r["fact"][0]["pattern"][1].update(regex=r"deadline of (\d+ days"),
        "payment-deadline: 'deadline of (\\\\d+ days' is not a valid regex or replacement: "
        "missing ), unterminated subpattern at position 12",
    ),
    (
        "invalid replacement",
        lambda r: r["copy"][0]["rule"][0].update(replace=r"\2"),
        "ticket: '\\\\\\\\([_*#])' is not a valid regex or replacement: invalid group reference 2 at position 1",
    ),
    (
        "replacement naming an unknown group",
        lambda r: r["copy"][0]["rule"][0].update(replace=r"\g<esc>"),
        "ticket: '\\\\\\\\([_*#])' is not a valid regex or replacement: unknown group name 'esc'",
    ),
    (
        "repeat count too large",
        lambda r: r["fact"][0]["pattern"][1].update(regex=r"deadline of (\d{99999999999}) days"),
        "payment-deadline: 'deadline of (\\\\d{99999999999}) days' is not a valid regex or replacement: "
        "the repetition number is too large",
    ),
    ("source without alias", lambda r: r.update(source=[{"path": "plan.md"}]), "a [[source]] entry: missing alias"),
    ("source of no document", lambda r: r.update(source=[{"alias": "notes", "path": "n.md"}]), f"notes: {SOURCE}"),
    (
        "source twice",
        lambda r: r.update(source=[{"alias": "plan", "path": "a.md"}, {"alias": "plan", "at": "a drive"}]),
        f"plan: {SOURCE}",
    ),
    (
        "source with a path and an at",
        lambda r: r.update(source=[{"alias": "plan", "path": "a", "at": "b"}]),
        f"plan: {SOURCE}",
    ),
    ("source with neither", lambda r: r.update(source=[{"alias": "ticket"}]), f"ticket: {SOURCE}"),
    ("excluded without a place", lambda r: r.update(excluded=[{"why": "old"}]), "an [[excluded]] entry: missing at"),
    ("excluded without a reason", lambda r: r.update(excluded=[{"at": "docs/source/"}]), "docs/source/: missing why"),
]


@pytest.mark.parametrize("edit, message", [row[1:] for row in REFUSALS], ids=[row[0] for row in REFUSALS])
def test_refused(edit, message):
    assert refused(edit) == message


def test_scope_record_loads():
    raw = tomllib.loads(REGISTER)
    raw.update(excluded=[{"at": "docs/source/", "why": "deprecated"}])
    assert register.prepare(raw) is raw


def test_month_first_register_loads():
    raw = tomllib.loads(REGISTER)
    raw.update(date_order="mdy")
    assert register.prepare(raw) is raw


def test_value_example_trimmed_on_both_sides_loads():
    raw = tomllib.loads(REGISTER)
    raw["fact"][0]["pattern"][0] = {"phrase": "a {value} board", "match": [{"text": "a 5' board", "captures": "5'"}]}
    assert register.prepare(raw)["fact"][0]["pattern"][0]["rx"]


def test_date_example_is_compared_in_iso():
    raw = tomllib.loads(REGISTER)
    raw["list"][0]["marker"]["match"].append({"text": "Answered 3 Nov 2026: yes", "captures": "2026-11-03"})
    assert register.prepare(raw)["list"][0]["marker"]["rx"]


def first(table, reg, text):
    found = register.compile_pattern(table, reg).search(text)
    return found and register.capture(table, found[found.re.groups], reg)


SEMANTICS = [
    ("phrase ignores case", {"phrase": "Acme Pay"}, {}, "ACME pay works", "ACMEpay"),
    ("phrase whitespace runs match any run", {"phrase": "Acme  Pay"}, {}, "Acme\n\tPay", "AcmePay"),
    ("phrase is literal", {"phrase": "a.b"}, {}, "axb", None),
    ("phrase ends on a word edge", {"phrase": "Acme Pay"}, {}, "Acme Payments", None),
    ("phrase starts on a word edge", {"phrase": "Acme Pay"}, {}, "XAcme Pay", None),
    ("phrase edged by punctuation", {"phrase": "(decided {date})"}, {}, "only (decided 2026-12-01).", "2026-12-01"),
    ("{id} takes a suffixed id whole", {"phrase": "question {id}"}, {}, "see question 2.1.", "2.1"),
    ("{id} takes a letter suffix whole", {"phrase": "question {id}"}, {}, "question 12a, then", "12a"),
    ("{id} takes no word", {"phrase": "question {id}"}, {}, "the question is whether", None),
    ("{value} leaves sentence punctuation", {"phrase": "within {value}"}, {}, "paid within 30.", "30"),
    ("{value} takes digit triplets", {"phrase": "within {value} days"}, {}, "within 1 000 days", "1000"),
    ("{value} keeps the decimals of a grouped number", {"phrase": "fee of {value}"}, {}, "fee of 5 000,50", "5000,50"),
    ("{value} keeps letters on a grouped number", {"phrase": "fee of {value}"}, {}, "fee of EUR5 000", "EUR5000"),
    ("{value} takes millions whole", {"phrase": "fee of {value}"}, {}, "fee of 1 000 000", "1000000"),
    ("{value} takes a range up to a grouped number", {"phrase": "{value} days"}, {}, "in 500-1 000 days", "500-1000"),
    ("{value} takes a range of grouped numbers", {"phrase": "{value} days"}, {}, "in 1 000-2 000 days", "1000-2000"),
    ("{value} takes no year before its number", {"phrase": "{value} seats"}, {}, "in 2026 500 seats", "500"),
    ("{value} takes no year after its number", {"phrase": "fee of {value}"}, {}, "fee of 5 000 2026 budget", "5000"),
    ("{value} takes no word before its number", {"phrase": "{value} days"}, {}, "within 120 days", "120"),
    ("{value} keeps a percent sign", {"phrase": "fee of {value}"}, {}, "a fee of 2.5%, due", "2.5%"),
    ("{value} keeps a currency sign", {"phrase": "fee of {value}"}, {}, "a fee of \u20ac30", "\u20ac30"),
    ("{value} leaves parentheses", {"phrase": "{value} days"}, {}, "(30 days)", "30"),
    ("{value} leaves a closing bracket", {"phrase": "within {value}"}, {}, "(within 30)", "30"),
    ("{value} leaves curly quotes", {"phrase": "{value} days"}, {}, "\u201c30 days\u201d", "30"),
    ("{value} leaves straight quotes", {"phrase": "fee of {value}"}, {}, 'a fee of "2.5%".', "2.5%"),
    ("{value} leaves a closing quote", {"phrase": "within {value}"}, {}, "within 30\u201d.", "30"),
    ("{value} needs a word character", {"phrase": "within {value} days"}, {}, "within ... days", None),
    ("{date} reads ISO", {"phrase": "on {date}"}, {}, "on 2026-11-03", "2026-11-03"),
    ("{date} numeric needs date_order", {"phrase": "on {date}"}, {}, "on 3.11.2026", None),
    ("{date} numeric with date_order", {"phrase": "on {date}"}, DMY, "on 3/11/2026", "2026-11-03"),
    ("{date} years have four digits", {"phrase": "on {date}"}, DMY, "on 3.11.26", None),
    ("{date} month word needs months", {"phrase": "on {date}"}, DMY, "on 3 November 2026", None),
    ("{date} month word in any case", {"phrase": "on {date}"}, MONTHS, "on 3. NOV 2026", "2026-11-03"),
    ("{date} month word with a dot", {"phrase": "on {date}"}, MONTHS, "on 3. Nov. 2026", "2026-11-03"),
    ("{date} dotted month word without", {"phrase": "on {date}"}, DOTTED, "on 3 Nov 2026", "2026-11-03"),
    ("regex keeps case", {"regex": r"deadline of (\d+)"}, {}, "Deadline of 3", None),
    ("regex has no implicit word edges", {"regex": r"of (\d+)"}, {}, "proof 12", "12"),
    ("regex capture keeps its edges", {"regex": r"within (\S+)"}, {}, "paid within (30).", "(30)."),
]


@pytest.mark.parametrize("table, reg, text, expected", [row[1:] for row in SEMANTICS], ids=[r[0] for r in SEMANTICS])
def test_pattern_semantics(table, reg, text, expected):
    assert first(table, reg, text) == expected


DATES = [
    ("ISO", "2026-11-03", {}, "2026-11-03"),
    ("three words that are no date", "soon or later", DMY, "soon or later"),
    ("day first", "3.11.2026", DMY, "2026-11-03"),
    ("month first", "11/3/2026", MDY, "2026-11-03"),
    ("dashes", "3-11-2026", DMY, "2026-11-03"),
    ("month word", "3 November 2026", MONTHS, "2026-11-03"),
    ("dotted month word", "3. Nov. 2026", DOTTED, "2026-11-03"),
    ("four-letter month word", "3 June 2026", MONTHS, "2026-06-03"),
    ("leap day", "29.02.2028", DMY, "2028-02-29"),
    ("leap day in a century divisible by 400", "29.02.2000", DMY, "2000-02-29"),
    ("January", "31.01.2026", DMY, "2026-01-31"),
    ("impossible date as written", "31.02.2026", DMY, "31.02.2026"),
    ("no leap day in a common year", "29.02.2026", DMY, "29.02.2026"),
    ("no leap day in other centuries", "29.02.1900", DMY, "29.02.1900"),
    ("no 31st in a 30-day month", "31.04.2026", DMY, "31.04.2026"),
    ("impossible ISO date as written", "2026-02-30", {}, "2026-02-30"),
    ("numeric without date_order as written", "3.11.2026", {}, "3.11.2026"),
    ("month word without months as written", "3 November 2026", {}, "3 November 2026"),
]


@pytest.mark.parametrize("text, reg, expected", [row[1:] for row in DATES], ids=[row[0] for row in DATES])
def test_norm_date(text, reg, expected):
    assert register.norm_date(text, reg) == expected


@pytest.mark.parametrize("value, expected", [("1 000", "1000"), (30, "30"), ("2,5  %", "2,5%")])
def test_norm_value(value, expected):
    assert register.norm_value(value) == expected
