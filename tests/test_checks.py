import pytest
from support import blocks, checks, docs, prepared, register

Finding, Match = checks.Finding, checks.Match


def test_clean_set_has_no_finding():
    assert checks.check(prepared(), docs()) == []


# Each row: one edit to one document of the clean set, and the one finding it causes.
DRIFTS = [
    (
        "fact-mismatch",
        {"plan": ("within 30 days", "within 14 days")},
        Finding(
            "fact-mismatch",
            "error",
            "payment-deadline",
            "plan",
            5,
            "Invoices are paid within 14 days of receipt. The cut-over itself is tracked as question 2.",
            'matched "within 14 days", captured "14", register value "30"',
        ),
    ),
    (
        "fact-thin",
        {"plan": ("the contract's deadline of 30 days has passed", "the contract's deadline")},
        Finding("fact-thin", "warning", "payment-deadline", "plan", None, None, "1 occurrence (line 5), minimum 2"),
    ),
    (
        "retired-back",
        {"summary": ("a single provider", "Acme Pay as its provider")},
        Finding(
            "retired-back",
            "error",
            "old-provider-name",
            "summary",
            3,
            "The plan keeps Acme Pay as its provider and pays invoices within **30** days.",
            'matched "Acme Pay"',
        ),
    ),
]


@pytest.mark.parametrize("edits, finding", [row[1:] for row in DRIFTS], ids=[row[0] for row in DRIFTS])
def test_one_edit_gives_one_finding(edits, finding):
    assert checks.check(prepared(), docs(**edits)) == [finding]


def test_copy_is_never_scanned_for_facts():
    drifted = docs(ticket=("the weekend of the 14th.", "the weekend of the 14th, within 14 days, through Acme Pay."))
    assert checks.check_facts(prepared(), drifted) == []


def test_findings_are_sorted_by_severity_then_document_and_line():
    # The checks find them as: plan warning, summary line 5, plan line 5, summary line 3.
    drifted = docs(
        plan=("Invoices are paid within 30 days of receipt.", "Invoices go through Acme Pay."),
        summary=("keeps a single provider and pays invoices within **30**", "left Acme Pay.\n\nIt pays within **14**"),
    )
    found = checks.check(prepared(), drifted)
    assert [(finding.code, finding.doc, finding.line) for finding in found] == [
        ("retired-back", "plan", 5),
        ("retired-back", "summary", 3),
        ("fact-mismatch", "summary", 5),
        ("fact-thin", "plan", None),
    ]


def patterns(*tables):
    return [dict(table, rx=register.compile_pattern(table, {})) for table in tables]


OVERLAPPING = patterns({"phrase": "within {value} days"}, {"regex": r"paid within (\d+)"})
PHRASE, REGEX = OVERLAPPING
NESTED = patterns(PHRASE, {"regex": r"(\d+) day"})
OCCURRENCES = [
    (
        "two patterns on one sentence count once",
        OVERLAPPING,
        "Invoices are paid within 30 days.",
        [Match(0, 13, 32, "paid within 30 days", "30", REGEX)],
    ),
    (
        "a match that ends inside another does not shorten it",
        NESTED,
        "Invoices are paid within 30 days.",
        [Match(0, 18, 32, "within 30 days", "30", PHRASE)],
    ),
    (
        "two statements in one paragraph count twice",
        OVERLAPPING,
        "Refunds go out within 30 days,\nand disputes close within 30 days.",
        [Match(0, 15, 29, "within 30 days", "30", PHRASE), Match(0, 50, 64, "within 30 days", "30", PHRASE)],
    ),
    (
        "every block is searched",
        OVERLAPPING,
        "# Paid within 30 days\n\n- Shipped within 5 days",
        [Match(0, 5, 19, "within 30 days", "30", PHRASE), Match(1, 8, 21, "within 5 days", "5", PHRASE)],
    ),
]


@pytest.mark.parametrize("tables, text, matches", [row[1:] for row in OCCURRENCES], ids=[row[0] for row in OCCURRENCES])
def test_occurrences(tables, text, matches):
    assert checks.occurrences(tables, blocks.parse(text)) == matches


def fact_findings(value, text, tables=OVERLAPPING, minimum=1):
    fact = {"id": "deadline", "value": value, "in": {"plan": minimum}, "pattern": tables}
    return checks.check_facts({"documents": ["plan"], "fact": [fact]}, {"plan": blocks.parse(text)})


# Each row: a register value and a sentence whose capture is that value written another way.
EQUAL = [
    ("space-grouped digits", "1000", "Invoices are settled within 1 000 days."),
    ("space-grouped register value", "1 000", "Invoices are settled within 1000 days."),
]


@pytest.mark.parametrize("value, text", [row[1:] for row in EQUAL], ids=[row[0] for row in EQUAL])
def test_value_written_another_way_compares_equal(value, text):
    assert fact_findings(value, text) == []


def mismatch(line, text, matched, captured, value):
    note = f'matched "{matched}", captured "{captured}", register value "{value}"'
    return Finding("fact-mismatch", "error", "deadline", "plan", line, text, note)


def test_merged_occurrence_is_a_mismatch_when_any_of_its_patterns_captures_another_value():
    # The regex matches first and captures "3", the register value; the phrase overlaps it and captures "30".
    disagreeing = patterns({"regex": r"paid within (\d)"}, {"phrase": "within {value} days"})
    text = "Invoices are paid within 30 days."
    assert fact_findings("3", text, disagreeing) == [mismatch(1, text, "within 30 days", "30", "3")]


def test_wrong_capture_belongs_to_its_own_occurrence_only():
    # The wrong capture starts at 8. Its paragraph has a right occurrence further on, and the next paragraph has a
    # right one whose span covers offset 8: neither is a mismatch.
    wrong = "Refunds within 14 days, invoices within 30 days."
    assert fact_findings("30", f"{wrong}\n\nBilled within 30 days.") == [
        mismatch(1, wrong, "within 14 days", "14", "30")
    ]


# Each row: a document with fewer occurrences than the minimum of 3, and the note that says where they are.
THIN = [
    ("no occurrence", "Invoices are paid late.", "0 occurrences, minimum 3"),
    ("several lines", "Paid within 30 days.\n\nShipped within 30 days.", "2 occurrences (lines 1, 3), minimum 3"),
    (
        "one paragraph is listed once",
        "Paid within 30 days, shipped within 30 days.",
        "2 occurrences (line 1), minimum 3",
    ),
]


@pytest.mark.parametrize("text, note", [row[1:] for row in THIN], ids=[row[0] for row in THIN])
def test_fact_thin_note(text, note):
    assert fact_findings("30", text, minimum=3) == [
        Finding("fact-thin", "warning", "deadline", "plan", None, None, note)
    ]
