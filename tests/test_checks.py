import tomllib

import pytest
from support import DEPENDENT, REGISTER, TEXTS, blocks, checks, docs, prepared, register

Finding, Match, Item = checks.Finding, checks.Match, checks.Item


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


def test_dependent_is_checked_for_its_minimum_alone():
    reg = register.prepare(tomllib.loads(REGISTER + DEPENDENT))
    assert checks.check(reg, docs()) == []
    reworded = docs(plan=("Refunds are affected first", "Refunds go first"))
    assert checks.check(reg, reworded) == [
        Finding("fact-thin", "warning", "refunds-first", "plan", None, None, "0 occurrences, minimum 1")
    ]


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


# Sections and item ids (R15, R19, R43).

# Each row: one edit to the plan, outside the section the ticket copies, and the one finding it causes.
LIST_DRIFTS = [
    (
        "section-missing: once, not once per item or citation",
        ("## Open questions", "## Questions"),
        Finding("section-missing", "config", "open-questions", "plan", None, None, 'no heading "Open questions"'),
    ),
    (
        "section-ambiguous: its list is skipped, not read in the first hit",
        ("## Terms", "## Working assumptions\n\nNone yet.\n\n## Terms"),
        Finding(
            "section-ambiguous",
            "config",
            "assumptions",
            "plan",
            None,
            None,
            '2 headings "Working assumptions" (lines 3, 17)',
        ),
    ),
    (
        "item-missing",
        ("- We launch to ten percent of customers first.\n", ""),
        Finding(
            "item-missing",
            "error",
            "decisions.soft-launch",
            "plan",
            None,
            None,
            'no item "soft-launch": key phrase "launch to ten percent" is in no item',
        ),
    ),
    (
        "item-moved: a reworded item",
        ("Duplicate webhook deliveries", "Duplicate deliveries"),
        Finding(
            "item-moved",
            "error",
            "findings.F1",
            "plan",
            20,
            "F1. Duplicate deliveries",
            'key phrase "duplicate webhook" is in no item',
        ),
    ),
    (
        "item-unregistered",
        ("has passed.\n", "has passed.\n\n### F3. Timeouts are not logged\n"),
        Finding(
            "item-unregistered",
            "error",
            "findings.F3",
            "plan",
            28,
            "F3. Timeouts are not logged",
            'no register entry for item "F3"',
        ),
    ),
    (
        "item-unregistered: a keyed block with no key phrase",
        ("customers first.", "customers first.\n- Refunds stay manual."),
        Finding(
            "item-unregistered",
            "error",
            "decisions",
            "plan",
            17,
            "Refunds stay manual.",
            "holds no registered key phrase",
        ),
    ),
    (
        "item-duplicate",
        ("### F2. Retry budget is unbounded", "### F2. Retry budget is unbounded\n\n### F2. Retry budget, again"),
        Finding(
            "item-duplicate",
            "error",
            "findings.F2",
            "plan",
            26,
            "F2. Retry budget, again",
            'local id "F2" is already held by the item at line 24',
        ),
    ),
    (
        "item-status: a marker on an item with no status",
        ("customers first.", "customers first (decided 2026-12-02)."),
        Finding(
            "item-status",
            "error",
            "decisions.soft-launch",
            "plan",
            16,
            "We launch to ten percent of customers first (decided 2026-12-02).",
            'matched "(decided 2026-12-02)", no register status',
        ),
    ),
    (
        "item-status: no marker on an item with a status",
        (" (decided 2026-12-01)", ""),
        Finding(
            "item-status",
            "error",
            "decisions.single-provider",
            "plan",
            15,
            "One payment provider only.",
            'no marker, register status "decided"',
        ),
    ),
    (
        "item-value",
        ("decided 2026-12-01", "decided 2026-12-02"),
        Finding(
            "item-value",
            "error",
            "decisions.single-provider",
            "plan",
            15,
            "One payment provider only (decided 2026-12-02).",
            'matched "(decided 2026-12-02)", captured "2026-12-02", register value "2026-12-01"',
        ),
    ),
    (
        "key-ambiguous",
        ("customers first.", "customers first, with one payment provider."),
        Finding(
            "key-ambiguous",
            "config",
            "decisions.single-provider",
            "plan",
            16,
            "We launch to ten percent of customers first, with one payment provider.",
            'key phrase "one payment provider" is also in the item at line 15',
        ),
    ),
]


@pytest.mark.parametrize("edit, finding", [row[1:] for row in LIST_DRIFTS], ids=[row[0] for row in LIST_DRIFTS])
def test_one_edit_to_a_list_or_its_section_gives_one_finding(edit, finding):
    assert checks.check(prepared(), docs(plan=edit)) == [finding]


def test_marker_value_written_another_way_compares_equal():
    assert checks.check(prepared(), docs(plan=("decided 2026-12-01", "decided 1 December 2026"))) == []


def test_status_without_a_value_is_checked_by_its_marker_alone():
    reg = prepared()
    del reg["list"][2]["items"][0]["value"]
    assert checks.check(reg, docs()) == []


def test_list_is_read_in_the_document_its_section_names():
    # The findings' section moves to the summary, which holds F1 only; the plan's F2 does not count.
    reg = prepared()
    reg["section"][2]["doc"] = "summary"
    drifted = docs(summary=("its date.", "its date.\n\n## Review findings\n\n### F1. Duplicate webhook deliveries"))
    assert checks.check(reg, drifted) == [
        Finding(
            "item-missing",
            "error",
            "findings.F2",
            "summary",
            None,
            None,
            'no item "F2": key phrase "retry budget" is in no item',
        )
    ]


def test_labelled_id_is_compared_as_its_label_normalizes_it():
    # "Finding {value}" captures "F1:", which its pattern trims to the registered F1.
    reg = prepared()
    reg["list"][1]["label"] = patterns({"phrase": "Finding {value}"})[0]
    texts = {**TEXTS, "plan": TEXTS["plan"].replace("### F1.", "### Finding F1:").replace("### F2.", "### Finding F2:")}
    assert checks.check(reg, {alias: blocks.parse(text) for alias, text in texts.items()}) == []


def test_renumbered_list_reports_each_registered_item_as_moved_and_the_last_as_unregistered():
    # The ticket takes the same edit, so the copy stays current.
    edit = ("1. What is", "1. Who signs off the cut-over?\n1. What is")
    found = checks.check(prepared(), docs(plan=edit, ticket=edit))
    assert [(finding.code, finding.entry, finding.line, finding.note) for finding in found] == [
        ("item-moved", "questions.1", 9, 'key phrase "refund window" is now in item 2'),
        ("item-moved", "questions.2", 10, 'key phrase "cut-over date" is now in item 3'),
        ("item-unregistered", "questions.3", 11, 'no register entry for item "3"'),
    ]


# Each row: the id of a list of the clean register, any key it overrides, a section as written, and the items found.
ITEMS = [
    (
        "ordered: top-level numbered items of every list in the section",
        "questions",
        {},
        "## Open questions\n\nNot an item.\n\n1. First question?\n   1. A numbered step.\n2. Second question?\n\n"
        "Later:\n\n1. A second list starts again.\n\n- An unordered item.\n",
        [
            Item(1, 2, "First question?\nA numbered step."),
            Item(2, 4, "Second question?"),
            Item(1, 6, "A second list starts again."),
        ],
    ),
    (
        "labelled: any block the label pattern matches",
        "findings",
        {},
        "## Review findings\n\n### F1. As a heading\n\nIts paragraph.\n\n### Notes\n\n| F2. As a row | open |\n\n"
        "F3. As a paragraph.\n\nFigure 4. Not a label.\n",
        [
            Item("F1", 1, "F1. As a heading\nIts paragraph."),
            Item("F2", 4, "F2. As a row | open"),
            Item("F3", 5, "F3. As a paragraph."),
        ],
    ),
    (
        "keyed: blocks of the shape at the shallowest level, one item per key phrase held",
        "decisions",
        {},
        "## Working assumptions\n\nOne payment provider, in a paragraph.\n\n- One payment provider only.\n"
        "  - Nested: a detail.\n- We launch to ten percent, with one payment provider.\n- Refunds stay manual.\n",
        [
            Item("single-provider", 2, "One payment provider only.\nNested: a detail."),
            Item("single-provider", 4, "We launch to ten percent, with one payment provider."),
            Item("soft-launch", 4, "We launch to ten percent, with one payment provider."),
            Item(None, 5, "Refunds stay manual."),
        ],
    ),
    (
        "keyed by heading: the section's own heading is not an item",
        "decisions",
        {"shape": "heading"},
        "## Working assumptions\n\n### One payment provider\n\nFor now.\n\n#### Rollout\n\n### Refunds\n",
        [Item("single-provider", 1, "One payment provider\nFor now.\nRollout"), Item(None, 4, "Refunds")],
    ),
]


@pytest.mark.parametrize("list_id, override, text, items", [row[1:] for row in ITEMS], ids=[row[0] for row in ITEMS])
def test_items_in(list_id, override, text, items):
    lst = dict(next(lst for lst in prepared()["list"] if lst["id"] == list_id), **override)
    assert checks.items_in(lst, blocks.parse(text)) == items


BULLETS = "- One payment provider only (decided 2026-12-01).\n- We launch to ten percent of customers first.\n"
TABLE = (
    "| Decision | Status |\n|---|---|\n| One payment provider only | (decided 2026-12-01) |\n"
    "| We launch to ten percent of customers first | working |\n"
)


def test_header_row_of_a_keyed_table_is_not_an_item():
    reg = prepared()
    reg["list"][2]["shape"] = "row"
    assert checks.check(reg, docs(plan=(BULLETS, TABLE))) == []


def test_key_phrase_held_by_an_item_with_the_empty_id_is_not_in_no_item():
    reg = prepared()
    reg["list"][1]["label"] = patterns({"regex": r"^(?:(F\d+)|Finding)\."})[0]
    drifted = docs(plan=("### F1. Duplicate", "### Finding. Duplicate"))
    assert [(found.code, found.entry, found.note) for found in checks.check(reg, drifted)] == [
        ("item-missing", "findings.F1", 'no item "F1": key phrase "duplicate webhook" is now in item '),
        ("item-unregistered", "findings.", 'no register entry for item ""'),
    ]


def test_missing_id_names_the_item_that_holds_its_key_phrase():
    found = checks.check(prepared(), docs(plan=("### F1. Duplicate", "### F9. Duplicate")))
    assert [(finding.code, finding.entry, finding.line, finding.note) for finding in found] == [
        ("item-missing", "findings.F1", None, 'no item "F1": key phrase "duplicate webhook" is now in item F9'),
        ("item-unregistered", "findings.F9", 20, 'no register entry for item "F9"'),
    ]


# References (R16).

SUMMARY_5 = "Two points are still tracked: question 1 on refunds, and question {}, which now has its date."
# Each row: one edit to one document of the clean set, and the one finding it causes.
BROKEN = [
    (
        "a citation in the summary of a plan list",
        {"summary": ("question 2, which", "question 7, which")},
        Finding(
            "ref-broken",
            "error",
            "cites-question",
            "summary",
            5,
            SUMMARY_5.format("7"),
            'matched "question 7", captured "7", lands on no item of "questions"',
        ),
    ),
    (
        "a suffixed id is not the item it starts with",
        {"summary": ("question 2, which", "question 2.1, which")},
        Finding(
            "ref-broken",
            "error",
            "cites-question",
            "summary",
            5,
            SUMMARY_5.format("2.1"),
            'matched "question 2.1", captured "2.1", lands on no item of "questions"',
        ),
    ),
]


@pytest.mark.parametrize("edits, finding", [row[1:] for row in BROKEN], ids=[row[0] for row in BROKEN])
def test_citation_of_no_item_is_broken(edits, finding):
    assert checks.check(prepared(), docs(**edits)) == [finding]


def with_reference(**table):
    # The clean register and one more reference: the clean set cites no keyed list and has no rival pattern.
    reg = prepared()
    reg["reference"].append(dict(table, rx=register.compile_pattern(table, reg)))
    return reg


def decisions_cited():
    return with_reference(id="cites-decision", list="decisions", regex=r"decision(?: on ([^.]+))?")


def cited(code, text, note):
    return Finding(code, "error", "cites-decision", "summary", 5, SUMMARY_5.format("2") + text, note)


# Each row: a sentence added to the summary that cites a keyed list by key phrase, and the findings it causes.
ONE_KEY = " See the decision on one payment provider."
NO_KEY = " See the decision on refunds."
TWO_KEYS = " See the decision on one payment provider and the launch to ten percent."
KEYED = [
    ("exactly one key phrase lands", ONE_KEY, []),
    (
        "a capture group that took no part is the empty id",
        " See the decision.",
        [cited("ref-broken", " See the decision.", 'matched "decision", captured "", lands on no item of "decisions"')],
    ),
    (
        "no key phrase",
        NO_KEY,
        [
            cited(
                "ref-broken",
                NO_KEY,
                'matched "decision on refunds", captured "refunds", lands on no item of "decisions"',
            )
        ],
    ),
    (
        "two key phrases",
        TWO_KEYS,
        [
            cited(
                "ref-ambiguous",
                TWO_KEYS,
                'matched "decision on one payment provider and the launch to ten percent", '
                'captured "one payment provider and the launch to ten percent", '
                'lands on 2 items of "decisions": single-provider, soft-launch',
            )
        ],
    ),
]


@pytest.mark.parametrize("text, findings", [row[1:] for row in KEYED], ids=[row[0] for row in KEYED])
def test_citation_of_a_keyed_item(text, findings):
    assert checks.check(decisions_cited(), docs(summary=("its date.", "its date." + text))) == findings


def test_span_matched_by_patterns_bound_to_two_lists_is_ambiguous_for_both():
    reg = with_reference(id="cites-finding", list="findings", regex=r"question (\d) on refunds")
    note = 'captured "1", patterns bound to other lists match it too'
    assert checks.check(reg, docs()) == [
        Finding(
            "ref-ambiguous",
            "error",
            "cites-question",
            "summary",
            5,
            SUMMARY_5.format("2"),
            f'matched "question 1", {note}: findings',
        ),
        Finding(
            "ref-ambiguous",
            "error",
            "cites-finding",
            "summary",
            5,
            SUMMARY_5.format("2"),
            f'matched "question 1 on refunds", {note}: questions',
        ),
    ]


def test_copy_is_never_scanned_for_citations():
    assert checks.check_refs(prepared(), docs(ticket=("the 14th.", "the 14th, see question 9."))) == []


QUESTION_2 = "2. When is the cut-over date?\n   Answered 2026-11-03: the weekend of the 14th.\n"
QUESTION_3 = ("the weekend of the 14th.", "the weekend of the 14th.\n3. Who signs off?")
# Each row: a register, edits to the clean set, and the findings. A citation lands on an item as found in the document,
# whatever the register lists. An edit to the open questions goes to the ticket too, so the copy stays current.
AS_FOUND = [
    (
        "a registered item missing from the document is no target",
        prepared,
        {"plan": (QUESTION_2, ""), "ticket": (QUESTION_2, "")},
        [
            ("item-missing", "questions.2", "plan", None),
            ("ref-broken", "cites-question", "plan", 5),
            ("ref-broken", "cites-question", "summary", 5),
        ],
    ),
    (
        "an unregistered item in the document is a target",
        prepared,
        {"plan": QUESTION_3, "ticket": QUESTION_3, "summary": ("question 2, which", "question 3, which")},
        [("item-unregistered", "questions.3", "plan", 12)],
    ),
    (
        "a registered keyed item missing from the document is no target",
        decisions_cited,
        {
            "plan": ("- We launch to ten percent of customers first.\n", ""),
            "summary": ("its date.", "its date. See the decision on the launch to ten percent."),
        },
        [("item-missing", "decisions.soft-launch", "plan", None), ("ref-broken", "cites-decision", "summary", 5)],
    ),
]


@pytest.mark.parametrize("reg, edits, findings", [row[1:] for row in AS_FOUND], ids=[row[0] for row in AS_FOUND])
def test_citation_resolves_against_the_items_found_in_the_document(reg, edits, findings):
    found = checks.check(reg(), docs(**edits))
    assert [(finding.code, finding.entry, finding.doc, finding.line) for finding in found] == findings


def test_citation_is_compared_as_its_pattern_normalizes_it():
    reg = with_reference(id="cites-point", list="questions", phrase="point {value}")
    assert checks.check(reg, docs(summary=("its date.", "its date. See point (2)."))) == []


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
        "two patterns on one span keep the register's order",
        patterns(PHRASE, {"regex": r"within (\d+) days"}),
        "Invoices are paid within 30 days.",
        [Match(0, 18, 32, "within 30 days", "30", PHRASE)],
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


def test_document_the_minimums_do_not_name_needs_no_occurrence():
    reg = prepared()
    reg["fact"][0]["in"] = {"plan": 2}
    assert checks.check(reg, docs(summary=("within **30** days", "within a month"))) == []


def stale(note, text, line=None):
    return Finding("copy-stale", "error", "ticket", "ticket", line, text, note)


CUT_OVER = "When is the cut-over date? Answered 2026-11-03: the weekend of the {}."
# Each row: one edit to the clean set, whose ticket copies the plan's open-questions section, and the findings in the
# order the alignment gives them: for each differing run the source's blocks, then the copy's.
STALE = [
    (
        "a block edited in the copy is a pair",
        {"ticket": ("the weekend of the 14th.", "the weekend of the 21st.")},
        [
            stale("only in the source (item)", CUT_OVER.format("14th")),
            stale("only in the copy (item)", CUT_OVER.format("21st"), 4),
        ],
    ),
    (
        "a block removed from the copy",
        {"ticket": ("1. What is the refund window for billing\\_v2 customers?\n", "")},
        [stale("only in the source (item)", "What is the refund window for billing_v2 customers?")],
    ),
    (
        "a block appended to the copy",
        {"ticket": ("the weekend of the 14th.\n", "the weekend of the 14th.\n3. Is the sandbox account shared?\n")},
        [stale("only in the copy (item)", "Is the sandbox account shared?", 6)],
    ),
    (
        "an item inserted in the source leaves the items after it equal",
        {"plan": ("1. What is the refund window", "1. Who owns the rollback plan?\n2. What is the refund window")},
        [stale("only in the source (item)", "Who owns the rollback plan?")],
    ),
    ("an edit outside the copied section", {"plan": ("within 30 days of receipt", "within 14 days of receipt")}, []),
]


@pytest.mark.parametrize("edits, findings", [row[1:] for row in STALE], ids=[row[0] for row in STALE])
def test_copy_of_a_section(edits, findings):
    assert checks.check_copies(prepared(), docs(**edits)) == findings


def copy_findings(source, copy, *rules):
    reg = {"documents": ["plan"], "copy": [{"id": "ticket", "of": "plan", "rule": patterns(*rules)}]}
    return checks.check_copies(reg, {"plan": blocks.parse(source), "ticket": blocks.parse(copy)})


# Each row: a whole document, its copy, the copy's rules, and the findings.
WHOLE = [
    (
        "block by block: a reflowed paragraph is equal, a changed table row is a pair",
        "# Terms\n\nInvoices are paid within 30 days.\n\n| Term | Days |\n|---|---|\n| Net | 30 |\n",
        "# Terms\n\nInvoices are paid\nwithin 30 days.\n\n| Term | Days |\n|---|---|\n| Net | 14 |\n",
        [],
        [stale("only in the source (row)", "Net | 30"), stale("only in the copy (row)", "Net | 14", 8)],
    ),
    (
        "rules run in order, on both sides",
        "Refunds are capped at 50 EUR.\n",
        "Refunds are capped at 50 euros.\n",
        [{"regex": "EUR", "replace": "€"}, {"regex": "€", "replace": "euros"}],
        [],
    ),
    (
        "a rule anchored at the start reads the block's text, as its examples did",
        "#1 priority is refunds.\n",
        "\\#1 priority is refunds.\n",
        [{"regex": r"^\\#", "replace": "#"}],
        [],
    ),
    (
        "a rule cannot reach the kind, so an item never equals a paragraph of the same text",
        "- Refunds are capped.\n",
        "Refunds are capped.\n",
        [{"regex": "^[A-Za-z]+: ", "replace": ""}],
        [
            stale("only in the source (item)", "Refunds are capped."),
            stale("only in the copy (para)", "Refunds are capped.", 1),
        ],
    ),
]


@pytest.mark.parametrize("source, copy, rules, findings", [row[1:] for row in WHOLE], ids=[row[0] for row in WHOLE])
def test_copy_of_a_whole_document(source, copy, rules, findings):
    assert copy_findings(source, copy, *rules) == findings


def test_one_changed_block_among_many_repeated_ones_is_one_pair():
    # 252 blocks, 250 of them one repeated item: difflib's autojunk would drop that item from the alignment and
    # report every block after the heading.
    rest = "\n" + "- TBD\n" * 250
    assert copy_findings("# Risks\n\nStatus: draft\n" + rest, "# Risks\n\nStatus: final\n" + rest) == [
        stale("only in the source (para)", "Status: draft"),
        stale("only in the copy (para)", "Status: final", 3),
    ]


NOTES = "# Notes\n\n## Setup\n\nRun it:\n\n```\nmake\n\n```\n\n\n## Usage\n\nCall it.\n\n\n"


def notes_register(**copy):
    sections = [
        {"id": "setup", "doc": "notes", "heading": "Setup"},
        {"id": "usage", "doc": "notes", "heading": "Usage"},
    ]
    return {"documents": ["notes"], "section": sections, "copy": [{"id": "mirror", "of": "notes", **copy}]}


# Each row: what the copy is of, and the raw lines render returns.
RENDERS = [
    (
        "a section runs from its heading to the line before the next block, whatever the copy's rules",
        {"section": "setup", "rule": patterns({"regex": "Run", "replace": "Ran"})},
        "## Setup\n\nRun it:\n\n```\nmake\n\n```\n",
    ),
    ("the last section ends in one newline", {"section": "usage"}, "## Usage\n\nCall it.\n"),
    ("a whole document is its text", {}, NOTES),
]


@pytest.mark.parametrize("copy, payload", [row[1:] for row in RENDERS], ids=[row[0] for row in RENDERS])
def test_render(copy, payload):
    assert checks.render(notes_register(**copy), {"notes": NOTES}, "mirror") == payload


def test_render_keeps_the_last_line_when_the_next_heading_follows_it():
    texts = {"notes": "## Setup\nRun it.\n## Usage\n"}
    assert checks.render(notes_register(section="setup"), texts, "mirror") == "## Setup\nRun it.\n"


@pytest.mark.parametrize("old, new", [("Setup", "Install"), ("Usage", "Setup")], ids=["missing", "ambiguous"])
def test_render_of_a_section_that_is_not_exactly_one_is_refused(old, new):
    texts = {"notes": NOTES.replace(f"## {old}", f"## {new}")}
    with pytest.raises(register.ConfigError, match='mirror: "notes" does not hold exactly one section "setup"'):
        checks.render(notes_register(section="setup"), texts, "mirror")


# The lookup before an edit (R51).

DEADLINE = (
    "fact",
    "payment-deadline",
    'value "30", minimum plan 2, summary 1',
    [
        ("plan", 5, 'matched "within 30 days"'),
        ("plan", 26, 'matched "deadline of 30 days"'),
        ("summary", 3, 'matched "within 30 days"'),
    ],
)
QUESTION_1 = (
    "item",
    "questions.1",
    'key "refund window"',
    [
        ("plan", 9, "the item, in copy ticket"),
        ("plan", 22, 'cited: matched "question 1"'),
        ("summary", 5, 'cited: matched "question 1"'),
    ],
)
QUESTION_2 = (
    "item",
    "questions.2",
    'key "cut-over date"',
    [
        ("plan", 10, "the item, in copy ticket"),
        ("plan", 5, 'cited: matched "question 2"'),
        ("summary", 5, 'cited: matched "question 2"'),
    ],
)
FINDING_1 = ("item", "findings.F1", 'key "duplicate webhook"', [("plan", 20, "the item")])

# Each row: a target in the clean set, and every entry the register ties to it.
TIED = [
    ("a fact is every occurrence in every document", "payment-deadline", [DEADLINE]),
    (
        "a retired fact has no place while it stays away",
        "old-provider-name",
        [("fact", "old-provider-name", "retired", [])],
    ),
    ("an item is the item and every citation that lands on it", "questions.2", [QUESTION_2]),
    ("a place is the facts its block states and the items it cites", "plan:5", [DEADLINE, QUESTION_2]),
    ("any line of a block names the block", "plan:11", [QUESTION_2]),
    ("a block below a heading item belongs to that item", "plan:22", [QUESTION_1, FINDING_1]),
    ("a block that no entry reads", "plan:1", []),
    ("a line above the first block", "plan:0", []),
    ("a place is read in its own document only", "summary:5", [QUESTION_1, QUESTION_2]),
]


@pytest.mark.parametrize("target, tied", [row[1:] for row in TIED], ids=[row[0] for row in TIED])
def test_where(target, tied):
    assert checks.where(prepared(), docs(), target) == tied


def test_where_names_an_item_the_register_does_not_hold():
    added = docs(
        plan=("   Answered 2026-11-03: the weekend of the 14th.\n", "   Answered 2026-11-03: the 14th.\n3. New?\n")
    )
    assert checks.where(prepared(), added, "plan:12") == [
        ("item", "questions.3", "no register entry", [("plan", 12, "the item, in copy ticket")])
    ]


def test_where_names_every_copy_that_holds_a_place():
    reg = prepared()
    reg["copy"].append({"id": "mirror", "of": "plan"})
    assert checks.where(reg, docs(), "questions.1")[0][3][0] == ("plan", 9, "the item, in copy ticket, mirror")


def test_where_of_a_place_takes_no_item_from_the_same_position_in_another_document():
    longer = docs(summary=("its date.", "its date.\n\nMore follows.\n\nAnd more."))
    assert checks.where(prepared(), longer, "summary:9") == []


@pytest.mark.parametrize("target", ["payment-deadline", "questions.2", "plan:10"])
def test_where_refuses_while_a_section_does_not_resolve(target):
    with pytest.raises(register.ConfigError, match='section "open-questions": no heading "Open questions"'):
        checks.where(prepared(), docs(plan=("## Open questions", "## Questions")), target)


def test_where_lands_a_citation_on_its_own_list_only():
    reg = with_reference(id="cites-finding", list="findings", regex=r"point (\d+)")
    assert checks.where(reg, docs(summary=("its date.", "its date. See point 1.")), "questions.1") == [QUESTION_1]


def test_where_reads_a_register_that_lacks_a_table():
    facts, lists = prepared(), prepared()
    for table in ("section", "list", "reference", "copy"):
        del facts[table]
    del facts["fact"][0]["in"], lists["fact"]
    alone = ("fact", "payment-deadline", 'value "30", minimum none', DEADLINE[3])
    assert checks.where(facts, docs(), "payment-deadline") == [alone]
    assert checks.where(lists, docs(), "questions.2") == [QUESTION_2]
    with pytest.raises(register.ConfigError, match="names no fact"):
        checks.where(register.prepare({"schema_version": 1}), {}, "plan:1")


def test_where_skips_a_keyed_block_that_holds_no_key_phrase():
    added = docs(plan=("- We launch to ten percent", "- Nothing is decided on pricing.\n- We launch to ten percent"))
    assert checks.where(prepared(), added, "plan:16") == []


def test_keyed_item_is_named_by_its_register_id_as_written():
    reg = decisions_cited()
    reg["list"][2]["items"][0]["id"] = "single provider"
    assert checks.where(reg, docs(summary=("its date.", "its date." + ONE_KEY)), "decisions.single provider") == [
        (
            "item",
            "decisions.single provider",
            'key "one payment provider"',
            [("plan", 15, "the item"), ("summary", 5, 'cited: matched "decision on one payment provider"')],
        )
    ]
    ambiguous = checks.check_refs(reg, docs(summary=("its date.", "its date." + TWO_KEYS)))
    assert [finding.note.rpartition(": ")[2] for finding in ambiguous] == ["single provider, soft-launch"]


REFUNDS = (
    "fact",
    "refunds-first",
    "rests on findings.F1, payment-deadline, minimum plan 1",
    [("plan", 22, 'matched "Refunds are affected first"')],
)
# Each row: a target in the clean set with the dependent added, and every entry the register ties to it (R55).
DEPENDENTS = [
    ("a fact lists the dependents that rest on it", "payment-deadline", [DEADLINE, REFUNDS]),
    ("an item lists the dependents that rest on it", "findings.F1", [REFUNDS, FINDING_1]),
    ("a place lists a dependent stated there with what it rests on", "plan:22", [REFUNDS, QUESTION_1, FINDING_1]),
    ("a place lists the dependents of a fact it states", "plan:5", [DEADLINE, REFUNDS, QUESTION_2]),
    ("an entry no dependent rests on lists none", "questions.2", [QUESTION_2]),
]


@pytest.mark.parametrize("target, tied", [row[1:] for row in DEPENDENTS], ids=[row[0] for row in DEPENDENTS])
def test_where_lists_dependents(target, tied):
    assert checks.where(register.prepare(tomllib.loads(REGISTER + DEPENDENT)), docs(), target) == tied


@pytest.mark.parametrize("target", ["deadline", "questions.9", "questions", "ticket:3", "plan:x"])
def test_where_refuses_a_target_that_names_nothing(target):
    with pytest.raises(register.ConfigError, match=f'"{target}" names no fact, no item \\(list.id\\) and no place'):
        checks.where(prepared(), docs(), target)
