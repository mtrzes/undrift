import tomllib

import pytest
from support import DEPENDENT, REGISTER, TEXTS, docs, prepared, register, selftest

Plant = selftest.Plant

# The clean set, entry by entry in register order: every plant is caught, and by the finding its kind expects.
CAUGHT = [
    Plant("questions.1", "caught", "item-missing"),
    Plant("questions.2", "caught", "item-missing"),
    Plant("findings.F1", "caught", "item-missing"),
    Plant("findings.F2", "caught", "item-missing"),
    Plant("decisions.single-provider", "caught", "item-missing"),
    Plant("decisions.soft-launch", "caught", "item-missing"),
    Plant("payment-deadline", "caught", "fact-mismatch"),
    Plant("old-provider-name", "caught", "retired-back"),
    Plant("cites-question", "caught", "ref-broken"),
    Plant("ticket", "caught", "copy-stale"),
]
NO_SECTION = "the section did not resolve"
# Copy rules that erase the planted word: after an answer's marker, and anywhere.
ANSWERS = {"regex": "Answered .*", "replace": "Answered", "match": [{"text": "Answered late", "gives": "Answered"}]}
UNMARKING = {"regex": " undrift$", "replace": "", "match": [{"text": "Scope undrift", "gives": "Scope"}]}
# A retired pattern that reads Markdown markers, which plain no longer holds: it can never report its wording.
MARKED = {"regex": r"\*\*Acme\*\*", "match": [{"text": "the **Acme** gateway"}], "reject": ["the Acme gateway"]}
NARROW = {"regex": r"question (\d)", "match": [{"text": "see question 2", "captures": "2"}], "reject": ["a question"]}
ELSEWHERE = {"phrase": "net {value} days", "match": [{"text": "net 30 days", "captures": "30"}]}
TIER = {"phrase": "tier {value}", "match": [{"text": "tier A", "captures": "A"}]}
# A pattern whose group takes no part in "within a month".
OPTIONAL = {
    "regex": r"within (?:(\d+) days|a month)",
    "match": [{"text": "within 30 days", "captures": "30"}],
    "reject": ["within reason"],
}
BULLETS = "- One payment provider only (decided 2026-12-01).\n- We launch to ten percent of customers first.\n"
HEADED = (
    "### Provider\n\nOne payment provider only (decided 2026-12-01).\n\n"
    "### Rollout\n\nWe launch to ten percent of customers first.\n"
)


def test_every_entry_of_the_clean_set_is_caught():
    assert selftest.selftest(prepared(), docs()) == CAUGHT


def test_dependent_is_skipped_for_it_states_no_value():
    reg = register.prepare(tomllib.loads(REGISTER + DEPENDENT))
    skipped = Plant("refunds-first", "skipped", "it states no value")
    assert selftest.selftest(reg, docs()) == [*CAUGHT[:8], skipped, *CAUGHT[8:]]


def test_callers_documents_are_left_as_they_were():
    parsed = docs()
    selftest.selftest(prepared(), parsed)
    assert parsed == docs()


# Each row: an edit to the clean register, edits to the clean set, and the plants that are no longer simply caught.
OUTCOMES = [
    (
        "a copy rule that swallows the planted word in a later block only",
        lambda raw: raw["copy"][0]["rule"].append(ANSWERS),
        {},
        [Plant("ticket", "missed", "no new error for line 4")],
    ),
    (
        "a copy whose first block is already stale is judged by its other blocks",
        lambda raw: raw["copy"][0]["rule"].append(UNMARKING),
        {"ticket": ("## Open questions", "## Open question")},
        [Plant("ticket", "missed", "no new error for line 3")],
    ),
    (
        "a copy stale in every block",
        None,
        {"ticket": (TEXTS["ticket"], "Moved to the wiki.\n")},
        [Plant("ticket", "skipped", "the copy holds no block that is not already stale")],
    ),
    (
        "a blind second pattern is not hidden by the live first one",
        lambda raw: raw["fact"][0]["pattern"][1].update(regex="deadline of (30) days"),
        {},
        [Plant("payment-deadline", "missed", 'no new error for pattern "deadline of (30) days"')],
    ),
    (
        "a retired fact with one live and one blind pattern",
        lambda raw: raw["fact"][1]["pattern"].append(MARKED),
        {},
        [Plant("old-provider-name", "missed", r'no new error for pattern "\*\*Acme\*\*"')],
    ),
    (
        "a reference pattern too narrow for the planted id reads 20 as item 2",
        lambda raw: raw.update(reference=[{"id": "cites-question", "list": "questions", **NARROW}]),
        {},
        [Plant("cites-question", "missed", "no new error for this reference")],
    ),
    (
        "a reference pattern that matches no citation",
        lambda raw: raw["reference"][0].update(phrase="issue {id}", match=[{"text": "issue 2", "captures": "2"}]),
        {},
        [Plant("cites-question", "skipped", "matches no citation in any document")],
    ),
    (
        "a fact with no occurrence",
        lambda raw: raw["fact"][0].update(pattern=[ELSEWHERE]),
        {},
        [Plant("payment-deadline", "skipped", "no occurrence in any document")],
    ),
    (
        "a value the bump cannot change: A. reversed is .A, which compares as A",
        lambda raw: raw["fact"][0].update(value="A", pattern=[TIER]),
        {"plan": ("within 30 days of receipt.", "at tier A."), "summary": ("within **30** days", "at tier A")},
        [Plant("payment-deadline", "skipped", "its value has no digit and reads the same reversed")],
    ),
    (
        "a section that did not resolve: its items, the citations of its list and its copy",
        None,
        {"plan": ("## Open questions", "## Questions")},
        [
            Plant("questions.1", "skipped", NO_SECTION),
            Plant("questions.2", "skipped", NO_SECTION),
            Plant("cites-question", "skipped", NO_SECTION),
            Plant("ticket", "skipped", NO_SECTION),
        ],
    ),
    (
        "an item the document does not hold",
        None,
        {"plan": ("- We launch to ten percent of customers first.\n", "")},
        [Plant("decisions.soft-launch", "skipped", "the document holds no such item")],
    ),
    (
        "a keyed item goes with the blocks below its head, so its key phrase does not join the item before it",
        lambda raw: raw["list"][2].update(shape="heading"),
        {"plan": (BULLETS, HEADED)},
        [],
    ),
    (
        "a match whose group took no part is passed over for the next one that captured",
        lambda raw: raw["fact"][0].update(pattern=[OPTIONAL]),
        {"plan": ("within 30 days", "within a month")},
        [],
    ),
    # The two rows below start from findings that already name the entry: only what the plant adds counts.
    ("a citation that is already broken is still caught", None, {"plan": ("as question 2.", "as question 7.")}, []),
    (
        "a blind pattern stays missed when the fact already mismatches elsewhere",
        lambda raw: raw["fact"][0]["pattern"][1].update(regex="deadline of (30) days"),
        {"summary": ("within **30** days", "within **14** days")},
        [Plant("payment-deadline", "missed", 'no new error for pattern "deadline of (30) days"')],
    ),
]


@pytest.mark.parametrize("edit, edits, changed", [row[1:] for row in OUTCOMES], ids=[row[0] for row in OUTCOMES])
def test_outcome(edit, edits, changed):
    raw = tomllib.loads(REGISTER)
    if edit:
        edit(raw)
    by_entry = {plant.entry: plant for plant in changed}
    expected = [by_entry.get(plant.entry, plant) for plant in CAUGHT]
    assert selftest.selftest(register.prepare(raw), docs(**edits)) == expected


TERMS = "Invoices are paid within {} days of receipt. The cut-over itself is tracked as question 2."
# Each row: the value the plan's first occurrence holds, and the value planted over it.
BUMPS = [
    ("the last digit goes up by one", "30", "31"),
    ("9 goes to 0, so the value keeps its length", "1 009", "1 000"),
    ("a value with no digit is reversed", "thirty", "ytriht"),
]


@pytest.mark.parametrize("written, planted", [row[1:] for row in BUMPS], ids=[row[0] for row in BUMPS])
def test_plant_fact_changes_the_capture_of_the_first_occurrence(written, planted):
    reg = prepared()
    runs = selftest.plant_fact(reg, docs(plan=("within 30 days", f"within {written} days")), reg["fact"][0])
    # The first pattern's run holds the planted value, and wants an error at any line.
    assert (runs[0][0]["plan"][2].plain, runs[0][1]) == (TERMS.format(planted), {None: 'pattern "within {value} days"'})


def cited(reg, list_id, regex, **edits):
    # The plain of the summary's last paragraph after the reference plant, for one more reference bound to a list.
    ref = {"id": "cites", "list": list_id, "regex": regex}
    ref["rx"] = register.compile_pattern(ref, reg)
    return selftest.plant_ref(reg, docs(**edits), ref)[0][0]["summary"][-1].plain


def test_plant_ref_appends_0_until_no_item_holds_the_id():
    # F1 with one 0 is F10, which the plan holds here, so the planted id is F100.
    edits = {
        "plan": ("has passed.\n", "has passed.\n\n### F10. Timeouts are not logged\n"),
        "summary": ("its date.", "its date. See finding F1."),
    }
    assert cited(prepared(), "findings", r"finding (F\d+)", **edits).endswith("its date. See finding F100.")


def test_plant_ref_cites_a_keyed_list_by_a_word_no_key_phrase_holds():
    edits = {"summary": ("its date.", "its date. See the decision on one payment provider.")}
    assert cited(prepared(), "decisions", r"decision on ([^.]+)", **edits).endswith("See the decision on undrift.")


def test_retired_wording_comes_back_in_the_only_document():
    raw = tomllib.loads(REGISTER)
    raw.update(documents=["plan"])
    raw["fact"][0]["in"] = {"plan": 2}
    plan_only = {alias: parsed for alias, parsed in docs().items() if alias != "summary"}
    assert Plant("old-provider-name", "caught", "retired-back") in selftest.selftest(register.prepare(raw), plan_only)
