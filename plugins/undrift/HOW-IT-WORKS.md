# How undrift works

undrift checks edited Markdown documents against a register and reports every place where they disagree with it.
This page describes what the engine does today. [README.md](README.md) has the install steps,
[SKILL.md](skills/doc-consistency/SKILL.md) the procedure an agent runs,
[register-schema.md](skills/doc-consistency/references/register-schema.md) every register key, and
[markdown-model.md](skills/doc-consistency/references/markdown-model.md) how Markdown becomes blocks. An id in brackets,
such as [R30], names the requirement a behaviour implements, in
[REQUIREMENTS.md](https://github.com/mtrzes/undrift/blob/main/REQUIREMENTS.md).

## Shape

```mermaid
flowchart LR
    files["register.toml<br/>alias.md per document and copy"] --> load
    subgraph engine["undrift.py"]
        load["load<br/>the only file reads"] --> prepare["register.prepare<br/>validate, compile, run examples"]
        load --> parse["blocks.parse<br/>Markdown to blocks"]
        prepare --> check["checks.check<br/>five checks, one list of findings"]
        parse --> check
    end
    check --> report["check<br/>the report"]
    check --> plants["selftest<br/>check again, once per plant"]
    prepare --> payload["render<br/>the text a copy should hold"]
    parse --> tied["where<br/>what the register ties to a target"]
```

| Module | Owns |
|---|---|
| `scripts/undrift.py` | arguments, reading files, printing, the exit code |
| `scripts/blocks.py` | Markdown to blocks, sections, extent, the form two copies are compared in |
| `scripts/register.py` | register validation, pattern compilation, example runs, the form values are compared in |
| `scripts/checks.py` | the five checks, `render` and `where` |
| `scripts/selftest.py` | the plants and the loop that runs `check` on each |

The four modules below `undrift.py` take text and dicts and return values. Only `undrift.py` reads files, prints and
exits, and nothing in the engine writes a file [P1]. The engine is standard library only, for Python 3.11 or later
[R31].

## Commands

```text
undrift.py check    REGISTER [--dir DIR] [--no-copies]
undrift.py render   REGISTER COPY_ID [--dir DIR]
undrift.py selftest REGISTER [--dir DIR] [--no-copies]
undrift.py where    REGISTER TARGET [--dir DIR]
```

- **Inputs.** REGISTER is a TOML file. Every alias in `documents` and the `id` of every `[[copy]]` is read from
  `<alias>.md` in the register's folder [R8]. An alias whose `[[source]]` entry has a `path` is read from that path
  instead, relative to the register's folder, so a local document is checked where it lives [R50]. With `--dir`,
  every alias is read from `<alias>.md` in DIR, whatever its source: that is how a kept round replays. All files are
  read as UTF-8. Every command reads every file. The exceptions read the documents and no copy: `where`, and
  `check` and `selftest` with `--no-copies`. Such a check runs no copy check and prints `copies not read` in its
  summary line; such a selftest plants in no copy [R28].
- **Loading.** The register is validated and every example in it is run [R12]. The first failure prints one line,
  `undrift: <message>`, on stderr and exits 2 with nothing checked. A file that is missing, a register that is not TOML
  and a table of the wrong shape fail the same way. An unquoted decimal keeps its digits: `value = 3.10` is `3.10`,
  not `3.1`. Output is UTF-8, whatever the locale.
- **`check`** prints the version line, a summary line, each finding and the totals [R29].
- **`selftest`** prints the version line, one line per plant and the totals [R36].
- **`render`** prints the text a copy should hold and nothing else, with no version line [R23].
- **`where`** prints the version line, each entry the register ties to TARGET with its places, and a count [R51].

`check`, `selftest` and `where` print the version line before they load anything, so it is there when a run exits 2.

| Exit | `check` | `selftest` | `render` |
|---|---|---|---|
| 0 | no error; warnings are allowed | no plant missed; skipped plants are allowed | the text was printed |
| 1 | an error, and no `config` finding | a plant was missed | never |
| 2 | loading failed, or a `config` finding | loading failed, or `check` has a `config` finding | see below |

`render` exits 2 when loading failed, when COPY_ID is not a registered copy, or when the copy's section does not
resolve to exactly one. `selftest` judges its plants only: errors that `check` reports do not change its exit code,
and with a `config` finding it still prints its plants before it exits 2 [R30]. `where` exits 0 when it printed,
`0 entries` included, and 2 when loading failed, when TARGET names nothing or when a registered section does not
resolve. A command line the parser refuses also exits 2.

## The report

```text
undrift 0.1.3
register.toml: schema 1, 2 documents, 1 copy

error   fact-mismatch   payment-deadline   plan:8
    matched "within 14 days", captured "14", register value "30"
    | Invoicing moves to the new provider in one cut-over. Invoices are paid within 14 days, as today.
error   copy-stale      ticket             ticket
    only in the source (item)
    | Does the refund window stay at 14 days after the cut-over?
error   copy-stale      ticket             ticket:3
    only in the copy (item)
    | Does the refund window stay at 30 days after the cut-over?
warning fact-thin       payment-deadline   summary
    0 occurrences, minimum 1
config  section-missing decision-log       plan
    no heading "Decisions"

3 errors, 1 warning, 1 configuration error
```

- A finding's first line holds its severity, its code, the register entry it names, and the document alias with the
  line of the block, where it has one. Each finding names exactly one entry: an item is `<list id>.<item id>`.
- The second line is the note: the matched text and captured value that caused the finding, or what is absent.
- The `|` line is the block's text, reflowed to one line with its markup kept and without its heading `#`, list
  marker or outer table pipes. A code block keeps its lines. A finding with no block to show, such as a missing
  item, a missing section or a thin fact, has no `|` line.
- Findings are ordered by severity (errors, warnings, then `config`), then by document alias, then by line. A finding
  with no line comes before the lined ones of its document.
- The totals line is always printed. A clean run prints the two header lines and the totals.

## Blocks, sections and items

A document is a flat list of blocks [R41]. [markdown-model.md](skills/doc-consistency/references/markdown-model.md)
defines the kinds, each block's `line`, `text` and `plain`, list numbering, sections and extent, and
[register-schema.md](skills/doc-consistency/references/register-schema.md#patterns) where each kind of pattern is
matched.

A list's items are found below its section's heading, by the list's `kind` [R15]:

- **`ordered`**: the top-level numbered items of every ordered list in the section. The local id is the number the
  parser counted, not the digits written.
- **`labelled`**: any block in the section whose `plain` matches the `label` pattern, whatever its kind or depth. The
  local id is the label's capture.
- **`keyed`**: the blocks of the list's `shape` at the shallowest level that shape has in the section. The section's
  own heading is never an item, and neither is a table's first row. The local id is the register id of the entry
  whose key phrase the item holds.

An item is its block plus that block's extent. Its body is the `plain` of each of those blocks, one block per line.
So a key phrase in a nested bullet belongs to the top-level item above it. A phrase's whitespace also matches the
line break between two blocks, so a key phrase or a phrase marker split between the item's block and a child block
still matches; a regex marker matches the body as written.

## Patterns and comparison

[register-schema.md](skills/doc-consistency/references/register-schema.md#patterns) defines phrases, regexes, the three
placeholders and the examples each pattern carries [R11, R12]. What it leaves to this page:

- **One form on both sides.** A captured value and the register value it is compared with both go through
  `register.capture`, by the pattern that captured: a `{date}` phrase converts to ISO, a `{value}` phrase trims the
  edges, and every pattern then drops all whitespace. A regex capture only drops whitespace [R18].
- **`{id}`** starts on a digit and runs on through word characters, dots and hyphens to a last word character. So
  `question 2.` captures `2`, and `2.1`, `2a` and `2-3` are each captured whole and cite no item `2`.
- **`{value}`** captures one token that holds a word character, or a space-grouped number with what is attached to it:
  `5 000,50`, `5 000/month` and `500–5 000` are captured whole and do not equal `5 000`. A word before the number is
  no part of it, so `fee of {value}` with the example `fee of EUR 100` is refused at load: write `fee of EUR {value}`.
- **`{value}`** edges lose characters of the Unicode categories for brackets, quotes and other punctuation (Ps, Pe,
  Pi, Pf, Po), except those whose Unicode name ends in `SIGN`. So `(30%).` compares as `30%`, and `$30,` as `$30`.
- **`{date}`** with month words reads day, month, year only: `November 3, 2026` does not match.
- **Word edges** of a phrase are lookarounds, not `\b`, so a phrase that starts or ends in punctuation still holds on
  word edges.
- **Local ids** are compared as text: `id = 1` in the register names the item the parser counted as 1. A citation's
  capture and the list's local ids are both put through the reference pattern's form before they are compared.
- **Examples are matched as written.** A document is matched through `plain`. A pattern that reads Markdown markers
  passes its own examples and matches nothing in a document.

## The checks

`check` runs five checks over the same register and blocks and sorts their findings into one list. No check reads
another's output. A list, a citation or a copy whose section did not resolve is skipped by the other checks, so a
missing section is reported once [R15].

### Sections

| Code | Severity | Raised when |
|---|---|---|
| `section-missing` | config | no heading in the section's document has its `heading` text |
| `section-ambiguous` | config | two or more headings have it |

Both name the section's id and carry no line. Their notes read `no heading "Decisions"` and
`2 headings "Notes" (lines 7, 11)` [R43].

### Ids

| Code | Severity | Raised when |
|---|---|---|
| `item-missing` | error | no item in the document holds a registered local id |
| `item-moved` | error | the item at a registered id does not hold that entry's key phrase |
| `item-unregistered` | error | an item has no register entry, or a keyed-shape block holds no key phrase |
| `item-duplicate` | error | a second block holds a local id of an ordered or labelled list |
| `item-status` | error | the marker is on an item with no `status`, or absent from one with a `status` |
| `item-value` | error | the marker's capture differs from the item's `value` |
| `key-ambiguous` | config | a key phrase is held by two items |

```text
no item "3": key phrase "sandbox account" is in no item
key phrase "refund window" is now in item 2
no register entry for item "F3"
holds no registered key phrase
local id "F1" is already held by the item at line 28
no marker, register status "answered"
matched "(decided 2026-12-01)", no register status
matched "(decided 2026-12-02)", captured "2026-12-02", register value "2026-12-01"
key phrase "retry budget" is also in the item at line 28
```

- `item-missing` has no line. Its note and `item-moved`'s say which item holds the key phrase now, or that none does.
- `item-moved` shows the item that stands at the id. A keyed item is found by its key phrase, so it never moves: it
  is there, missing, or there twice.
- `item-unregistered` on a keyed list names the list's id, since the block has no local id.
- `item-duplicate` is raised once per extra block. The first block with the id is the item every other check reads.
- `key-ambiguous` is raised once per extra item, at that item.
- The marker is read only on an item that holds its key phrase: a moved item's marker belongs to another entry.
- A decision list is a keyed list whose marker captures a date. It has no check of its own [R19].

### References

| Code | Severity | Raised when |
|---|---|---|
| `ref-broken` | error | a citation lands on no item of the list its pattern is bound to |
| `ref-ambiguous` | error | it lands on several items, or patterns bound to different lists match one span |

```text
matched "question 9", captured "9", lands on no item of "questions"
matched "question 2", captured "2", patterns bound to other lists match it too: risks
```

- A citation is a match of a reference pattern in any block of any document, the list's own section included.
  Copies are not read [R16].
- It resolves against the items found in the list's home document, not against the register's entries. A citation
  of an item that is registered and missing is broken.
- For an ordered or labelled list the capture must equal one local id. For a keyed list it must contain exactly one
  item's key phrase; with two, the note ends `lands on 2 items of "decisions": provider, launch`.
- Spans that overlap are one citation. When patterns bound to different lists match it, each gets `ref-ambiguous`.
- A citation that lands on the wrong item, because the list was renumbered, raises nothing here. The renumbering
  itself raises `item-moved`.

### Facts

| Code | Severity | Raised when |
|---|---|---|
| `fact-mismatch` | error | an occurrence captured a value that differs from the fact's `value` |
| `fact-thin` | warning | a document holds fewer occurrences than its minimum in `in` |
| `retired-back` | error | a pattern of a `retired` fact matches anywhere in a document |

```text
matched "within 14 days", captured "14", register value "30"
1 occurrence (line 5), minimum 2
matched "Acme Pay"
```

- An occurrence is a matched span in one block. Overlapping matches from several patterns are one occurrence, and
  two statements in one paragraph are two [R18].
- An occurrence mismatches when any match inside it captured another value. The finding shows the first such match.
- Every document is searched. A document that `in` does not name has no minimum, and its mismatches still count.
- `fact-thin` has no line. Its note lists the lines that did match.
- Copies are never searched for facts or retired wording [R21].

### Copies

| Code | Severity | Raised when |
|---|---|---|
| `copy-stale` | error | a block of the source or of the copy has no equal block on the other side |

```text
only in the source (item)
only in the copy (item)
```

- The source is the whole document, or one section with its heading line [R23].
- The copy's rules are applied in order to each block's `text`, on both sides. A block is then compared as its kind
  and that text. The list number and the level are not compared, so a renumbered or re-indented copy is equal, and
  so is a section the destination nests under a deeper heading. A rule cannot reach the kind.
- The two block lists are aligned with `difflib.SequenceMatcher` and `autojunk` off. With it on, a block repeated
  often in a document of 200 blocks or more drops out of the alignment, and the blocks around it are misreported.
- Each block outside an equal run is one finding, so an edited block is a pair. Both name the copy's id as entry and
  document. A copy-side finding has the block's line; a source-side one has none. The `|` line shows the block as
  written, before the rules.
- The source wins: any difference makes the copy stale [R24]. The engine does not say whether a copy-only block is an
  edit made in the copy or a removal from the source.

## `render`

`render REGISTER COPY_ID` prints the source text a copy should hold, as it stands in the source's file and without
the copy's rules [R23]. For a whole-document copy that is the file's text. For a section copy it is the lines from
the heading's line to the line before the next block after the section, with the blank lines that close them replaced
by one newline.

## `where`

`where REGISTER TARGET` prints what the register ties to a target, for an agent to read before it edits [R51]. It
uses the functions `check` uses, so the two agree on every match. It judges nothing: a drifted value is listed like
any other. It lists nothing while a registered section does not resolve to exactly one heading: the items of that
section and the copies of it cannot be found, so a list would be short without saying so. It then exits 2 with what
`check` reports for the section.

`where examples/round/register.toml plan:17`, on the repository's example round, prints the item the line holds:

```text
undrift 0.1.3
item    questions.2        key "cut-over date"
    plan:17      the item, in copy ticket
    plan:3       cited: matched "question 2"
    summary:5    cited: matched "question 2"

1 entry
```

| TARGET | Names | Prints |
|---|---|---|
| `payment-deadline` | a fact, by its id | the fact |
| `questions.2` | a registered item, as a finding names it | the item |
| `plan:5` | a place: a document's alias and a line | each fact the block states, each item it belongs to or cites |

- A **fact** is printed with its value and minimums, or `retired`, and with every occurrence in every document, as
  the fact check counts them.
- An **item** is named as a finding names it and printed with its key phrase, or `no register entry`, then the
  item's own block, then every citation that lands on it, in any document. A registered item that its document does
  not hold prints nothing, and neither does a block of a keyed list that holds no key phrase: it has no id.
- A **place** is the last block that starts at or above the line, so any line of a paragraph names it. A block belongs
  to an item when it is the item's block or in its extent.
- A place line ends with `in copy` and the copies that hold that block: a whole-document copy holds every block of
  its source, a section copy the blocks of its section. No copy file is read.
- Entries are printed facts first, then items, each in register order. `0 entries` means no fact and no item reads
  the block.
- A target that is no fact, no registered item and no place is refused: `"deadline" names no fact, no item (list.id)
  and no place (alias:line)`.

What it does not list: anything the register does not hold, a wording no pattern matches [R27], and a section whose
registered heading the block is. Where two blocks hold one local id, both are printed under that name, each with
every citation of it; `check` reports the second as `item-duplicate`.

## `selftest`

`selftest` runs `check` once on the documents as they are, then once per plant on a copy of the parsed blocks with one
drift planted in memory [R36]. A plant is caught when that run adds an error that names the planted entry. A finding
the unplanted run already had does not count, unless the plant adds a second one equal to it, and neither does a
warning.

| Entry | Plant, each in a run of its own |
|---|---|
| each registered item | the item's block and its extent are removed; the other items keep their numbers |
| each pattern of a fact | the pattern's first capture is changed: its last digit goes up by one, 9 to 0 |
| each pattern of a retired fact | the pattern's first `match` example is parsed and appended to the first document |
| each reference | its first citation is pointed at an id that no item of its list holds |
| each copy | the word `undrift` is appended to every block that is not already `copy-stale` |

A captured value with no digit is reversed instead. A reference's planted id is the cited one with `0` appended until
no item holds it (`2` becomes `20`), or the word `undrift` for a keyed list. A fact pattern with no occurrence gets no
run. All blocks of a copy are planted in one run.

```text
undrift 0.1.3
caught  questions.1        item-missing
caught  questions.2        item-missing
caught  questions.3        item-missing
caught  decisions.single-provider item-missing
missed  payment-deadline   no new error for pattern "deadline of (30) days", planted "31"
caught  old-provider-name  retired-back
skipped cites-question     matches no citation in any document
caught  ticket             copy-stale

6 caught, 1 missed, 1 skipped
```

Plants are listed in register order: the items of every list, then facts, references and copies.

- **`caught`** lists the codes of the new errors. A fact is caught only when every planted pattern is, and a copy
  only when every planted block gets a new `copy-stale` at its own line.
- **`missed`** names the first plant that added no error: `this item`, `this reference`, the fact pattern or the
  copy's line. A changed fact and a reference also show the planted text. Usual causes are a fact pattern that can
  match only its registered value, a reference pattern too narrow to read the planted id, and a copy rule that erases
  the difference. A working pattern is missed too when it can never match the planted text, or when the plant turns a
  drifted occurrence into the registered value.
- **`skipped`** gives the reason, and the entry stays unproven. It does not fail the run. The reasons are
  `the section did not resolve`, `the document holds no such item`, `no occurrence in any document`,
  `its value has no digit and reads the same reversed`, `matches no citation in any document` and
  `the copy holds no block that is not already stale`.

What a clean selftest does not prove:

- that a pattern is broad enough to match a rewording [R27];
- a fact pattern with no occurrence, when another pattern of the fact has one: it gets no plant and no line;
- a blind fact pattern whose planted text another pattern of the same fact reports;
- an item's key phrase or marker: removing the item proves only that the list reads it;
- any citation but a pattern's first, and any section entry, which has no plant.

## Known limits

- **A register is trusted input.** Its aliases and paths can name any file you can read, `check` and `render` print
  from those files, and its regexes run with no time limit. Read a register you did not write before you run it.
- **A paraphrase goes uncaught** when it matches no pattern and trips no minimum [R27]. undrift checks consistency
  with the register, not truth.
- **A reference-style link and a footnote mark stay as written.** `[30][terms]` and `30[^1]` keep their brackets, so a
  value there needs an inline link or a regex that allows for them.
- **Code indented by four spaces is not read as code.** A line in it that starts with a list marker is a list item.
  Fence such code.
- **One marker per item.** The marker is read at its first match in an item. A second marker in the same item, with
  another date, is not compared.
- **A table header is told by position.** In a keyed list of rows, the row after a block that is not a row is never
  an item. A table with no header row loses its first row to this, and a second table set off from the first by
  blank lines only has its header read as an item.
- **A block that holds two key phrases** of a keyed list is the item of both entries, and a marker in it is read for
  both.
- **A code fence on a list marker's own line** is not read as a fence. Its closing fence then opens one, which can hide
  the rest of the file.
- **`{id}` stops at an en dash and a slash**, so `2–9` and `2/9` are read as item 2.
- **`.5%` equals `5%`**: the dot at the edge of a `{value}` is trimmed as punctuation.
- **Bracketed text directly before parenthesised prose** is read as a link, and the prose is dropped.
- **Composed and decomposed accents do not match**: `é` as one character differs from `e` with a combining accent.
- **A reference pattern that matches bare ids** also matches an item's own label. The selftest may plant there, and
  its outcome then says nothing about a citation.
- **An insert into an ordered list** renumbers what follows. Each later registered item is `item-moved`, and the
  `item-unregistered` finding shows the list's last block, not the inserted one.
- **A citation matched by two patterns bound to one list** is reported once per pattern.
- **A regex group that took no part in its match** reads as the empty id in a label or a reference. In a fact it is
  a `fact-mismatch` whose note says `captured "None"`.
- **A source-side `copy-stale` has no line.** Its line belongs to the source's file; find the block by its text.
- **Columns shift for long names.** The code is padded to 15 characters and the entry to 18, so `item-unregistered`
  or `decisions.single-provider` pushes the rest of its line to the right. A match that spans lines of a code block
  puts a line break in its note.
- **`render` needs every registered file**, the copy's own included. Start a copy that does not exist yet as an
  empty file.
- **`where` reads a line below the last block as that block**, since a block's last line is not kept. A blank line
  between two blocks names the block above it.
- **A source's `path` is read as Markdown whatever the file holds.** The engine does not look at its name. An
  `[[excluded]]` entry and a source's `at` are records for the agent: nothing compares them with what exists.
- **Unknown register keys are ignored**, and `id = 1` and `id = "1"` in one list name the same item without a
  refusal. `has the wrong shape` reports any type error met while loading, by the error's class, not by the entry.
- **A byte order mark stays in the text.** A file that starts with a UTF-8 byte order mark keeps it on its first
  line, so a heading on that line is read as a paragraph. A fetched section copy that starts with one shows a
  `copy-stale` pair on its heading.
- **The parser reads a subset of Markdown.** A table row that does not start with `|` is paragraph text. A data row
  of dashes only is dropped as a delimiter row. An asterisk next to a non-space is taken as emphasis, so `2*3` reads
  `23` in `plain`. A `>` that starts a line is taken as a quote marker and dropped, so a wrapped line `> 200 ms`
  reads `200 ms` and `>= 10` reads `= 10`: keep the sign off the start of a line, or write `\>`. Backslash-escaped
  backticks still open a code span. A line's trailing backslash is dropped as a hard break. Where a quote starts or
  ends is not read: a quoted line straight after a paragraph joins it, two quoted lists with only a blank line
  between them count on as one, and a fence opened inside a quote runs to a closing fence, its code lines losing a
  leading `>` of their own. [markdown-model.md](skills/doc-consistency/references/markdown-model.md) lists what falls
  through as a paragraph.
- **One platform's export is tested.** Google Docs' Markdown export, taken through Drive, passed the parser gate on
  2026-12-11 on one real document and on two synthetic ones that are kept as test fixtures. No other platform is tested.
  The selftest has run on one real export, on 2026-12-19, with a draft register: no plant was missed.
  [exporting.md](skills/doc-consistency/references/exporting.md) says what that export does to a document and what to
  check after an export.
