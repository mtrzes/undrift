# The Markdown model

The engine reads every document and copy as a flat list of blocks, one pass over the lines, with no inline tree. Write
patterns against this model, not against how the document looks when rendered.

## Blocks

| Kind | What it is |
|---|---|
| `heading` | an ATX heading, `#` to `######`; closing `#`s dropped. Setext underlines are not headings. |
| `para` | consecutive non-blank lines, joined with one space; anything the parser does not know (a rule such as `---`, HTML) |
| `item` | a line starting with `-`, `*`, `+`, `1.` or `1)`, plus the lines that continue it; a spaced rule (`* * *`, `- - -`) parses as an unordered item. Inside an open paragraph only a bullet or `1.` starts a list, so a wrapped line starting `2024. ` continues it; left of an open item's text such a line is outside that item and is an item itself |
| `row` | one table row (a line starting with `\|`); cells trimmed and joined with ` \| `, delimiter row dropped |
| `text` | a fenced code block (backticks or tildes), kept verbatim, line breaks included, fences dropped |

A line's leading quote markers are dropped before the line is read: `>` and the space after it, if any, at up to
three spaces of indent, repeated where quotes nest. So `> 1. text` is an ordered item with number 1, a line that holds
only `>` is a blank line, and a quoted block equals the same block unquoted. A `\>` is not a marker, and neither is a
`>` inside a code block that an unquoted fence opened.

Each block has a `line` (where it starts, as findings cite it), a `level` and two strings:

- `text`: the block reflowed to one line, whitespace collapsed, hard line breaks reflowed away, markup and link
  destinations kept. Copies are compared on `text`, so a changed link is a difference.
- `plain`: `text` with emphasis markers (`*`, `**`, `_`, `__`, `~~`) and backslash escapes removed, a link reduced to
  its label, an autolink to its address, an image to its alt text, and inline code to its content. Underscores inside a
  word stay (`snake_case`), and an asterisk between spaces stays (`2 * 3`). **Every pattern and key phrase matches
  `plain`**, so `within **30** days` matches `within {value} days`. A code block's `plain` is its `text`. A
  reference-style link (`[text][ref]`) and a footnote mark (`[^1]`) stay as written.

## Levels and numbering

- A heading's level is 1 to 6. An item's level is its list depth: 1 for a top-level item, 2 for one nested in it.
- A paragraph, row or code block outside any list has level 0. One indented into an item (after a blank line, at the
  item's content indent) has the item's level plus one, so it belongs to that item.
- An ordered item's `n` is counted, not read: a list starts at its first item's number and counts by position after
  that, whatever digits later items carry. `1. 1. 1.` is 1, 2, 3; `3. 7. 1.` is 3, 4, 5.
- A heading, or a block at the list's depth or shallower, ends the list. The next list starts from its own first
  number, so items resumed with `4.` after a paragraph count 4, 5, ...
- A different marker at the same depth (`1)` after `1.`, `*` after `-`) starts a new list.
- An item is nested only when it is indented to the text of the item above it: three spaces under `1.`, four under
  `10.`. Indented less, it is the list's next item if its marker is the same, and it starts a new list if not.

## Sections and extent

- A **section** is a heading and every block up to the next heading of the same or a shallower level. The register
  names it by heading text, compared with the heading's `plain` regardless of case and whitespace runs. Numbers stay:
  `## 2. Open questions` is not `Open questions`.
- The **extent** of a block is what belongs to it. For a heading, its section. For a row, nothing. For any other block,
  the blocks after it with a greater level, stopping at a heading: an item's extent is its nested items and indented
  paragraphs.

## Copies

A copy is compared block by block on `kind: text`. The list number `n` and the level are not part of the comparison,
so renumbering or re-indenting alone is not a difference, and one inserted item does not make the rest differ.
