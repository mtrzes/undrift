# ADR-0001: A document is a flat list of blocks, and every check reads only that list

- Status: Accepted
- Enforced by: test_blocks `test_construct`, `test_plain`, `test_sections`, `test_extent`, the five fixtures R41 names
  (`test_reflowed_paragraph_keeps_its_identity`, `test_changed_link_destination_is_detected`,
  `test_drifted_table_value_is_found`, `test_lazy_one_one_one_counts_one_two_three`,
  `test_list_resumed_with_four_after_a_paragraph_counts_on`) and `test_export_fixture`

## Context
The engine reads Markdown exported from wherever a document lives (R5). Exports of one document differ between
platforms in line breaks, list digits and indentation, and a copy's destination rewrites escapes and nesting. The
checks need three things from a parser: a line number for evidence, text that survives reflowing, and list numbers
that survive lazy numbering. A full CommonMark tree would be a dependency or several hundred lines, and the engine is
standard library only under a line budget ([ADR 0008](0008-line-budget.md)).

## Decision
- `blocks.parse` is one pass over lines, with no inline tree. A document is a list of
  `Block(kind, line, level, n, text, plain)`.
  [markdown-model.md](../../plugins/undrift/skills/undrift/references/markdown-model.md) defines the model, and agents
  write patterns against it.
- There are five kinds: `heading` (ATX only), `para`, `item`, `row` and `text` (a fenced code block). Anything else
  falls through as a `para`, which is still matched and compared (R41).
- `text` keeps inline markup and link destinations; `plain` removes them. Every pattern and key phrase matches
  `plain`, so emphasis cannot hide a value. Copies compare `text`, so a changed link destination is a difference.
- An ordered item's number is counted as CommonMark counts it: the list's first number, then position, whatever
  digits later items carry.
- A line's leading quote markers are dropped before the line is read. A quoted block is the same block as the
  unquoted one, so a list that an export wraps in a quote is still a list of items. There is no quote kind and no
  quote flag: like a heading's level and a list's depth, a quote is not part of what a block is.
- Two notions are derived from the list and no others: a section and an extent.
- Two blocks are equal copies when their kind and `text` are equal. `canon` leaves out the list number and the level,
  so one inserted item, or a destination that nests a section deeper, does not make every later block differ.
- The checks read blocks only. `render` alone returns raw lines, cut at the line numbers the blocks carry.
- A platform is claimed only after its real export was read block by block against the document, with
  `dev/dump_blocks.py`: Google Docs' Markdown export and hand-written Markdown first, others as their exports become
  easy to reach (R49). Real exports stay private (R4). A synthetic document exported from each claimed platform is
  committed under `tests/fixtures/exports/`, with its expected block list in `test_blocks`.

## Consequences
A label, a reference and a fact pattern see one block at a time, so a statement or a citation split across two blocks
is not matched. A key phrase and a marker see an item's whole body, its block and the blocks that belong to it. What
the parser does not model can hide drift or invent it; the cases known today are under "Known limits" in
[HOW-IT-WORKS.md](../../plugins/undrift/HOW-IT-WORKS.md). Today the fixtures are hand-written Markdown
and two Google Docs exports, and Google Docs' Markdown export is the one claimed platform. A new construct costs one
row in `test_blocks`.

## Reconsider if
A real export gets numbering or structure wrong in a way a line pass cannot read (D3: a converter from the platform's
own format), a claimed platform needs setext headings or another construct that now falls through, or a check needs a
position inside a block's markup.
