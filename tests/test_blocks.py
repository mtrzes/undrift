import pytest
from support import EXPORTS, blocks

B = blocks.Block

CONSTRUCTS = [
    ("heading", "## Open  questions ##", [B("heading", 1, 2, None, "Open questions", "Open questions")]),
    ("hash without space is text", "#tag", [B("para", 1, 0, None, "#tag", "#tag")]),
    (
        "item joins its continuation and lazy lines",
        "- first\n  continued\nlazy",
        [B("item", 1, 1, None, "first continued lazy", "first continued lazy")],
    ),
    (
        "crlf heading drops its closing hashes",
        "## T ##\r\nx",
        [B("heading", 1, 2, None, "T", "T"), B("para", 2, 0, None, "x", "x")],
    ),
    ("tab-indented item nests", "- a\n\t- b", [B("item", 1, 1, None, "a", "a"), B("item", 2, 2, None, "b", "b")]),
    (
        "a heading ends the list before it",
        "1. a\n# H\n1. b",
        [B("item", 1, 1, 1, "a", "a"), B("heading", 2, 1, None, "H", "H"), B("item", 3, 1, 1, "b", "b")],
    ),
    (
        "another delimiter starts a new list",
        "1. a\n1) b",
        [B("item", 1, 1, 1, "a", "a"), B("item", 2, 1, 1, "b", "b")],
    ),
    (
        "nested list depth",
        "- a\n  - b\n    1. c\n- d",
        [
            B("item", 1, 1, None, "a", "a"),
            B("item", 2, 2, None, "b", "b"),
            B("item", 3, 3, 1, "c", "c"),
            B("item", 4, 1, None, "d", "d"),
        ],
    ),
    (
        "indented paragraph after a blank line belongs to the item",
        "1. a\n\n   more\n\nout",
        [B("item", 1, 1, 1, "a", "a"), B("para", 3, 2, None, "more", "more"), B("para", 5, 0, None, "out", "out")],
    ),
    (
        "table rows, delimiter row dropped",
        "| Term | Value |\n|:---|---:|\n|  a | 2\\|3 |\n| b | |",
        [
            B("row", 1, 0, None, "Term | Value", "Term | Value"),
            B("row", 3, 0, None, "a | 2\\|3", "a | 2|3"),
            B("row", 4, 0, None, "b |", "b |"),
        ],
    ),
    (
        "a table row ends the paragraph on the line above",
        "Totals:\n| a | b |",
        [B("para", 1, 0, None, "Totals:", "Totals:"), B("row", 2, 0, None, "a | b", "a | b")],
    ),
    (
        "fenced code is one text block",
        "```py\nx = *1*\n\n  y\n```\nafter",
        [B("text", 1, 0, None, "x = *1*\n\n  y", "x = *1*\n\n  y"), B("para", 6, 0, None, "after", "after")],
    ),
    (
        "a fence ends the paragraph on the line above",
        "Run it:\n```\nmake\n```",
        [B("para", 1, 0, None, "Run it:", "Run it:"), B("text", 2, 0, None, "make", "make")],
    ),
    ("unclosed fence runs to the end", "~~~\na\n```", [B("text", 1, 0, None, "a\n```", "a\n```")]),
    (
        "fence inside an item",
        "- a\n\n  ```\n  code\n  ```",
        [B("item", 1, 1, None, "a", "a"), B("text", 3, 2, None, "code", "code")],
    ),
    (
        "unknown blocks fall through as paragraphs",
        "<br>\n\n---",
        [B("para", 1, 0, None, "<br>", "<br>"), B("para", 3, 0, None, "---", "---")],
    ),
    (
        "a quoted list is read through its markers and counts on",
        "> 3. **a**  \n> 7. b  \n> 1. c",
        [B("item", 1, 1, 3, "**a**", "a"), B("item", 2, 1, 4, "b", "b"), B("item", 3, 1, 5, "c", "c")],
    ),
    (
        "a quoted nested list keeps its depth",
        "> * a\n>   * b\n> * c",
        [B("item", 1, 1, None, "a", "a"), B("item", 2, 2, None, "b", "b"), B("item", 3, 1, None, "c", "c")],
    ),
    (
        "quoted heading and table row",
        "> # H\n> | a | b |",
        [B("heading", 1, 1, None, "H", "H"), B("row", 2, 0, None, "a | b", "a | b")],
    ),
    (
        "a bare quote marker is a blank line",
        "> a\n>\n> b",
        [B("para", 1, 0, None, "a", "a"), B("para", 3, 0, None, "b", "b")],
    ),
    ("nested quote markers all go", "> > a\n>> b\n>  > c", [B("para", 1, 0, None, "a b c", "a b c")]),
    (
        "a marker needs no space, and counts only unescaped at the line start",
        ">5 > 4\n\n\\> c",
        [B("para", 1, 0, None, "5 > 4", "5 > 4"), B("para", 3, 0, None, "\\> c", "> c")],
    ),
    (
        "a marker after four spaces of indent is text",
        "   > a\n\n    > b",
        [B("para", 1, 0, None, "a", "a"), B("para", 3, 0, None, "> b", "> b")],
    ),
    (
        "a quote indented into an item belongs to it",
        "- a\n\n  > note",
        [B("item", 1, 1, None, "a", "a"), B("para", 3, 2, None, "note", "note")],
    ),
    (
        "a quote marker inside an unquoted fence is code text",
        "```\n> code\n```\n> after",
        [B("text", 1, 0, None, "> code", "> code"), B("para", 4, 0, None, "after", "after")],
    ),
    (
        "a fence opened and closed inside a quote",
        "> ```\n> x\n>\n>   y\n> ```\n> after",
        [B("text", 1, 0, None, "x\n\n  y", "x\n\n  y"), B("para", 6, 0, None, "after", "after")],
    ),
    (
        "backtick line with a later backtick is not a fence",
        "```js``` is inline code\n\nnext",
        [
            B("para", 1, 0, None, "```js``` is inline code", "js is inline code"),
            B("para", 3, 0, None, "next", "next"),
        ],
    ),
    (
        "ordered marker other than 1 continues a paragraph",
        "released in\n2024. Since then",
        [B("para", 1, 0, None, "released in 2024. Since then", "released in 2024. Since then")],
    ),
    (
        "ordered marker other than 1 continues an item",
        "1. See the\n   2. section",
        [B("item", 1, 1, 1, "See the 2. section", "See the 2. section")],
    ),
    (
        "an item indented less than the text above it is the list's next item, and the list counts on",
        "1. a\n2. b\n  1. c\n3. d",
        [B("item", n, 1, n, text, text) for n, text in enumerate("abcd", 1)],
    ),
    (
        "items all numbered 1 count on past a nested bullet list",
        "1. a\n   - b\n1. c",
        [B("item", 1, 1, 1, "a", "a"), B("item", 2, 2, None, "b", "b"), B("item", 3, 1, 2, "c", "c")],
    ),
    (
        "a bullet indented less than the text above it ends the list, and the next number starts one",
        "1. a\n  - b\n2. c\n3. d",
        [
            B("item", 1, 1, 1, "a", "a"),
            B("item", 2, 1, None, "b", "b"),
            B("item", 3, 1, 2, "c", "c"),
            B("item", 4, 1, 3, "d", "d"),
        ],
    ),
    (
        "a list from 1 interrupts a paragraph and counts on",
        "intro\n1. a\n7. b",
        [B("para", 1, 0, None, "intro", "intro"), B("item", 2, 1, 1, "a", "a"), B("item", 3, 1, 2, "b", "b")],
    ),
    (
        "lines split on newlines only",
        "a\x0cb\u2028c\r\n\r\nd",
        [B("para", 1, 0, None, "a b c", "a b c"), B("para", 3, 0, None, "d", "d")],
    ),
]


@pytest.mark.parametrize("markdown, expected", [row[1:] for row in CONSTRUCTS], ids=[row[0] for row in CONSTRUCTS])
def test_construct(markdown, expected):
    assert blocks.parse(markdown) == expected


PLAIN = [
    ("**bold** and __strong__", "bold and strong"),
    ("*em* and _em_ and ***both***", "em and em and both"),
    ("~~gone~~ now", "gone now"),
    ("snake_case and max_retries stay", "snake_case and max_retries stay"),
    ("2 * 3 = 6", "2 * 3 = 6"),
    ("a \\* b \\_c\\_ \\(d\\)", "a * b _c_ (d)"),
    ("see [the label](https://x.com/a_(b)) here", "see the label here"),
    ("![alt text](img.png)", "alt text"),
    ('[![terms](b.svg)](https://x.com/y "within 45 days") apply', "terms apply"),
    ("<https://example.com/a_b>", "https://example.com/a_b"),
    ("<ops@example.com>", "ops@example.com"),
    ("`a *b* \\c` and ``x ` y``", "a *b* \\c and x ` y"),
    ("See [`config.toml`](https://x.com/c) here", "See config.toml here"),
    ("*see `x`* and _`y`_", "see x and y"),
]


@pytest.mark.parametrize("markdown, expected", PLAIN, ids=[row[0] for row in PLAIN])
def test_plain(markdown, expected):
    assert blocks.parse(markdown)[0].plain == expected


def canons(markdown):
    return [blocks.canon(block) for block in blocks.parse(markdown)]


def test_reflowed_paragraph_keeps_its_identity():
    source = canons("Invoices are paid\nwithin 30 days.")
    assert source == ["para: Invoices are paid within 30 days."]
    assert canons("Invoices are paid within  \n30 days.") == source
    assert canons("Invoices are\\\npaid within 30\ndays.") == source


def test_changed_link_destination_is_detected():
    old, new = (
        blocks.parse("See [the runbook](https://example.com/v1)."),
        blocks.parse("See [the runbook](https://example.com/v2)."),
    )
    assert old[0].plain == new[0].plain == "See the runbook."
    assert blocks.canon(old[0]) != blocks.canon(new[0])


def test_drifted_table_value_is_found():
    table = "| Term | Value |\n|---|---|\n| Payment deadline | **{}** days |\n| Fee cap | 2 % |"
    source, copy = blocks.parse(table.format(30)), blocks.parse(table.format(14))
    assert [i for i, (a, b) in enumerate(zip(source, copy, strict=True)) if blocks.canon(a) != blocks.canon(b)] == [1]
    assert (source[1].plain, copy[1].plain) == ("Payment deadline | 30 days", "Payment deadline | 14 days")


DOCUMENT = "# Plan\n## Open questions\n- a\n### Detail\ntext\n## Other\n## open  QUESTIONS\n- b\n## 2. Open questions"


@pytest.mark.parametrize(
    "heading, expected",
    [
        ("Missing", []),
        (
            "Plan",
            [["Plan", "Open questions", "a", "Detail", "text", "Other", "open QUESTIONS", "b", "2. Open questions"]],
        ),
        ("Open questions", [["Open questions", "a", "Detail", "text"], ["open QUESTIONS", "b"]]),
    ],
)
def test_sections(heading, expected):
    found = blocks.sections(blocks.parse(DOCUMENT), heading)
    assert [[block.text for block in section] for section in found] == expected


@pytest.mark.parametrize(
    "markdown, index, expected",
    [
        ("# A\n## B\ntext\n# C", 0, 3),
        ("# A\n## B\ntext\n# C", 1, 3),
        ("1. a\n   - x\n\n   more\n2. b", 0, 3),
        ("1. a\n   - x\n\n   more\n2. b", 1, 2),
        ("1. a\n   - x\n## H\n   - y", 0, 2),
        ("1. a\n2. b\n   - x", 1, 3),
        ("| a |\n- x", 0, 1),
        ("a\n- x", 0, 2),
    ],
)
def test_extent(markdown, index, expected):
    assert blocks.extent(blocks.parse(markdown), index) == expected


EXPORTED = {
    "google-docs-lists.md": [
        B("heading", 1, 1, None, "**Probe**", "Probe"),
        B(
            "para",
            3,
            0,
            None,
            "This document is synthetic: every name and number in it is made up.",
            "This document is synthetic: every name and number in it is made up.",
        ),
        B("heading", 5, 2, None, "**Long list**", "Long list"),
        B("item", 7, 1, 1, "One.", "One."),
        B("item", 8, 1, 2, "Two.", "Two."),
        B("item", 9, 1, 3, "Three.", "Three."),
        B("item", 10, 1, 4, "Four.", "Four."),
        B("item", 11, 1, 5, "Five.", "Five."),
        B("item", 12, 1, 6, "Six.", "Six."),
        B("item", 13, 1, 7, "Seven.", "Seven."),
        B("item", 14, 1, 8, "Eight.", "Eight."),
        B("item", 15, 1, 9, "Nine.", "Nine."),
        B("item", 16, 2, 1, "Child of nine.", "Child of nine."),
        B("item", 17, 1, 10, "Ten.", "Ten."),
        B("item", 18, 2, 1, "Child of ten.", "Child of ten."),
        B("item", 19, 2, 2, "Second child of ten.", "Second child of ten."),
        B("item", 20, 3, 1, "Grandchild.", "Grandchild."),
        B("item", 21, 1, 11, "Eleven.", "Eleven."),
        B("item", 22, 1, 12, "Twelve.", "Twelve."),
        B("item", 23, 2, None, "Bullet under twelve.", "Bullet under twelve."),
        B("item", 24, 1, 13, "Thirteen.", "Thirteen."),
        B("heading", 26, 2, None, "**Bullets with numbers inside**", "Bullets with numbers inside"),
        B("item", 28, 1, None, "Alpha.", "Alpha."),
        B("item", 29, 2, 1, "First under alpha.", "First under alpha."),
        B("item", 30, 2, 2, "Second under alpha.", "Second under alpha."),
        B("item", 31, 1, None, "Beta.", "Beta."),
        B("heading", 33, 2, None, "**Paragraphs**", "Paragraphs"),
        B(
            "para",
            35,
            0,
            None,
            "Plain paragraph one. Plain paragraph two. Spaced paragraph one.",
            "Plain paragraph one. Plain paragraph two. Spaced paragraph one.",
        ),
        B("para", 39, 0, None, "Spaced paragraph two.", "Spaced paragraph two."),
        B("para", 41, 0, None, "After the spaced ones.", "After the spaced ones."),
        B(
            "para",
            43,
            0,
            None,
            "After an empty paragraph. \\> 5 retries start this paragraph. \\>= 10 in total starts this one.",
            "After an empty paragraph. > 5 retries start this paragraph. >= 10 in total starts this one.",
        ),
        B("heading", 47, 2, None, "**Code**", "Code"),
        B(
            "para",
            49,
            0,
            None,
            "max\\_retries \\= 3 \\> not a quote Inline pay\\_gateway code.",
            "max_retries = 3 > not a quote Inline pay_gateway code.",
        ),
    ],
    "hand-written.md": [
        B("heading", 1, 1, None, "Launch plan", "Launch plan"),
        B(
            "para",
            3,
            0,
            None,
            "Owner: **Dana** Updated 2026-12-01, after the *pilot*.",
            "Owner: Dana Updated 2026-12-01, after the pilot.",
        ),
        B("heading", 6, 2, None, "Open questions", "Open questions"),
        B("item", 8, 1, 1, "Is the refund window _14_ or 30 days?", "Is the refund window 14 or 30 days?"),
        B("item", 9, 1, 2, "Who owns the cut\\-over date?", "Who owns the cut-over date?"),
        B("item", 10, 2, 1, "Finance signs off.", "Finance signs off."),
        B("item", 11, 2, 2, "Ops schedules it.", "Ops schedules it."),
        B(
            "item",
            12,
            1,
            3,
            "Is the sandbox account shared? See [the runbook](https://example.com/runbook_v2).",
            "Is the sandbox account shared? See the runbook.",
        ),
        B("para", 15, 2, None, "It was shared in the pilot.", "It was shared in the pilot."),
        B("para", 17, 0, None, "Answered so far: none.", "Answered so far: none."),
        B("item", 19, 1, 4, "Does the fee cap apply to refunds?", "Does the fee cap apply to refunds?"),
        B("item", 20, 1, 5, "Who signs the contract?", "Who signs the contract?"),
        B("heading", 22, 2, None, "Payment terms", "Payment terms"),
        B("row", 24, 0, None, "Term | Value", "Term | Value"),
        B("row", 26, 0, None, "Payment deadline | **30** days", "Payment deadline | 30 days"),
        B("row", 27, 0, None, "Fee cap | 2\\.5 %", "Fee cap | 2.5 %"),
        B("row", 28, 0, None, "Contact | <billing@example.com>", "Contact | billing@example.com"),
        B(
            "para",
            30,
            0,
            None,
            "Invoices go through `pay_gateway` \\(see below\\).",
            "Invoices go through pay_gateway (see below).",
        ),
        B("text", 32, 0, None, "max_retries = 3", "max_retries = 3"),
        B("item", 36, 1, None, "Notes", "Notes"),
        B("item", 37, 2, None, "snake_case names stay intact", "snake_case names stay intact"),
        B("item", 38, 2, None, "~~Acme Pay~~ is retired", "Acme Pay is retired"),
    ],
    "google-docs.md": [
        B("heading", 1, 1, None, "**Launch plan**", "Launch plan"),
        B(
            "para",
            3,
            0,
            None,
            "Owner: **Dana**. Updated 2026-12-01, after the *pilot*. "
            "This document is synthetic: every name and number in it is made up.",
            "Owner: Dana. Updated 2026-12-01, after the pilot. "
            "This document is synthetic: every name and number in it is made up.",
        ),
        B("heading", 5, 2, None, "**Open questions**", "Open questions"),
        B("item", 7, 1, 1, "Is the refund window 14 or 30 days?", "Is the refund window 14 or 30 days?"),
        B("item", 8, 1, 2, "Who owns the cut-over date?", "Who owns the cut-over date?"),
        B("item", 9, 2, 1, "Finance signs off.", "Finance signs off."),
        B("item", 10, 2, 2, "Ops schedules it.", "Ops schedules it."),
        B(
            "item",
            11,
            1,
            3,
            "Is the sandbox account shared? See [the runbook](https://example.com/runbook_v2).",
            "Is the sandbox account shared? See the runbook.",
        ),
        B("item", 12, 1, 4, "Does the fee cap apply to refunds?", "Does the fee cap apply to refunds?"),
        B("para", 14, 0, None, "Answered so far: none.", "Answered so far: none."),
        B("item", 16, 1, 5, "Who signs the contract?", "Who signs the contract?"),
        B("item", 17, 1, 6, "Is snake\\_case kept in export\\_names?", "Is snake_case kept in export_names?"),
        B("heading", 19, 2, None, "**Decisions**", "Decisions"),
        B("item", 21, 1, None, "**D1.** Go-live is 15 March 2027\\.", "D1. Go-live is 15 March 2027."),
        B("item", 22, 1, None, "**D2.** Support runs in two regions.", "D2. Support runs in two regions."),
        B("item", 23, 2, None, "EU first.", "EU first."),
        B("item", 24, 2, None, "US one month later.", "US one month later."),
        B("item", 25, 3, None, "Pending the contract.", "Pending the contract."),
        B("item", 26, 1, None, "**D3.** The fee cap is 2.5 %.", "D3. The fee cap is 2.5 %."),
        B("heading", 28, 3, None, "**Payment terms**", "Payment terms"),
        B("row", 30, 0, None, "Term | Value", "Term | Value"),
        B("row", 32, 0, None, "Payment deadline | **30** days", "Payment deadline | 30 days"),
        B("row", 33, 0, None, "Fee cap | 2.5 %", "Fee cap | 2.5 %"),
        B("row", 34, 0, None, "Budget | 44 000 EUR", "Budget | 44 000 EUR"),
        B(
            "para",
            36,
            0,
            None,
            "Invoices go through pay\\_gateway (see below). A batch is \\> 10 rows.",
            "Invoices go through pay_gateway (see below). A batch is > 10 rows.",
        ),
        B("heading", 38, 2, None, "**Quoted points**", "Quoted points"),
        B("item", 40, 1, 1, "**First point.** Text of the point.", "First point. Text of the point."),
        B("item", 41, 1, 2, "**Second point.** More text.", "Second point. More text."),
        B(
            "item",
            42,
            1,
            3,
            "Last point. An indented paragraph with no list.",
            "Last point. An indented paragraph with no list.",
        ),
        B("para", 45, 0, None, "A quoted sentence from the pilot notes.", "A quoted sentence from the pilot notes."),
        B("heading", 47, 4, None, "**Notes**", "Notes"),
        B(
            "para",
            49,
            0,
            None,
            "Line one of a paragraph line two after a line break. "
            "1\\. A typed number that is not a list item. \\* A typed star, and \\#not a heading.",
            "Line one of a paragraph line two after a line break. "
            "1. A typed number that is not a list item. * A typed star, and #not a heading.",
        ),
    ],
}


def test_every_export_fixture_has_its_block_list():
    assert sorted(path.name for path in EXPORTS.glob("*.md")) == sorted(EXPORTED)


@pytest.mark.parametrize("name", sorted(EXPORTED))
def test_export_fixture(name):
    assert blocks.parse((EXPORTS / name).read_text(encoding="utf-8")) == EXPORTED[name]
