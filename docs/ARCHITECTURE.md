# undrift v1: architecture proposal

Status: proposal, 2026-12-10, nothing built. [REQUIREMENTS.md](../REQUIREMENTS.md) is the contract; this document says
how to build it. Once the ADRs in section 9 and the plugin's `HOW-IT-WORKS.md` exist, this file is deleted: each
settled point then has one home, as in reweigh.

## 1. Repository and plugin layout

```
undrift/
  .claude-plugin/marketplace.json        Claude Code marketplace, source ./plugins/undrift
  .agents/plugins/marketplace.json       Codex marketplace, same source
  .github/workflows/tests.yml            R48
  AGENTS.md                              agent rules for this repository (table of areas, then rules)
  CHANGELOG.md  LICENSE  README.md  REQUIREMENTS.md
  pyproject.toml  uv.lock                dev tools only: pytest, ruff, their config (R47)
  dev/dump_blocks.py                     prints the blocks of an export: the R49 gate tool
  docs/adr/                              section 9
  examples/round/                        R33: register.toml, plan.md, summary.md, ticket.md (a section copy)
  tests/
    support.py                           the synthetic document set as strings (R37), small builders
    test_blocks.py  test_register.py  test_checks.py  test_selftest.py
    test_cli.py  test_repository.py
    fixtures/exports/<platform>.md       synthetic documents exported from real platforms (R49, Q1)
  plugins/undrift/                       the only folder that ships
    .claude-plugin/plugin.json
    .codex-plugin/plugin.json            "skills": "./skills/", no mcpServers
    README.md  HOW-IT-WORKS.md
    scripts/
      undrift.py                         the shell: CLI, files, printing, exit code (PEP 723 header)
      blocks.py                          pure: Markdown to blocks (R41)
      register.py                        pure: validate, compile, run examples (R9 to R13, R43)
      checks.py                          pure: the checks and render (R15 to R24)
      selftest.py                        pure: mutators and the plant loop (R36)
    skills/undrift/
      SKILL.md                           the round procedure (Part B, R32)
      references/register-schema.md      R33, with one complete register
      references/markdown-model.md       R41: the block model, as agents need it to write patterns
      references/exporting.md            R5, R33: per platform, tested or untested
```

The skill runs the engine as reweigh's skill runs `bridge.py`, by a path relative to the skill's folder:

```
uv run --no-project --no-config --script ../../scripts/undrift.py check register.toml
```

Mirrored from reweigh: the two marketplaces and two manifests over one plugin folder, `plugins/<name>/scripts/` with
pure rule modules and one entry script, `HOW-IT-WORKS.md` as the home of behaviour, `docs/adr/` in the same six
sections, `AGENTS.md` with the "Before you change" table, `dev/` tools that import what the plugin defines, a
gitignored `TODO.md`, `tests/support.py` as the only shared test module, and one version in the manifests and the
changelog checked by `test_repository`.

Deliberate divergences:

- No `.mcp.json`, `codex-mcp.json` or lock file beside the script. No server (D1) and no dependencies, so there is
  nothing to lock.
- Tests and examples at the repository root, not under the plugin. An install then holds only the skill and about 700
  lines of engine.
- pytest and ruff through a root `pyproject.toml`. R47; reweigh uses unittest and locks the script's own dependencies.
- CI also runs on pushes to `main`, and runs the engine on `examples/`. R48.
- The engine carries its version as a constant. R29 prints it; a test ties it to both manifests and the changelog.

## 2. Engine modules

Functional core, imperative shell, as reweigh's ADR 0005. Four pure modules take text and dicts and return values.
They import only `re`, `difflib`, `collections`, `unicodedata` and each other; `test_repository` checks that exact list.
A module joins the list only by an edit to this sentence, and only if it reaches no file, clock, environment or
process. `undrift.py` alone reads files, parses arguments, prints and exits.

Data types:

- **Blocks, findings, matches, items, plants: `collections.namedtuple`.** They are immutable, compare by value, print
  readably in a failing test, and `_replace` is the whole mutation mechanism. Findings, blocks, items and plants also
  hash by value (the selftest needs set difference over findings); a match carries its pattern table and is compared,
  never hashed. Dataclasses would add annotations to untyped code for nothing.
- **The register: the dict `tomllib` returns.** `prepare` validates the dict and returns it, changed in place: each
  pattern table, and each item's key phrase, gains a compiled `rx`. No class mirrors the schema, because a mirror is a
  second schema that drifts.
- **Documents: `{alias: [Block]}`**, documents and copies alike. The register says which alias is which.

Pipeline for `check`:

```
shell   raw   = tomllib.load(register.toml)
        texts = {alias: read(<dir>/<alias>.md)}          for each document and copy; a missing file is ConfigError
core    reg   = register.prepare(raw)                    schema, ids, examples (R12); raises ConfigError
        docs  = {alias: blocks.parse(text)}
        found = checks.check(reg, docs)                  [Finding]
shell   print version line, findings, totals; exit with exit_code(found)
```

Signatures (every one has a non-test caller in this pipeline, R46):

```python
# blocks.py
Block = namedtuple("Block", "kind line level n text plain")
def parse(text)                    # -> [Block]
def sections(blocks, heading)      # -> [[Block]]: every section under a heading with this text (0, 1 or more)
def extent(blocks, i)              # -> index after the last block that belongs to blocks[i]
def canon(block)                   # -> the one-line form two copies are compared by

# register.py
class ConfigError(Exception)
def prepare(reg)                   # -> reg in place; raises ConfigError naming the entry id and the failing example
def compile_pattern(table, reg)    # -> re.Pattern, from {phrase=...} or {regex=...}; reg gives {date} its forms
def capture(table, text, reg)      # -> the form both sides compare in: norm_date or {value} edge trim, then norm_value
def norm_value(value)              # -> value with all whitespace removed (R18)
def norm_date(text, reg)           # -> a {date} capture as YYYY-MM-DD, by the register's date_order and months (R11)

# checks.py
Finding = namedtuple("Finding", "code severity entry doc line text note")
Match   = namedtuple("Match", "index start end matched captured pattern")
Item    = namedtuple("Item", "id index body")
def check(reg, docs)               # -> [Finding], the five checks below concatenated and sorted
def check_sections(reg, docs)      # R15, R43
def check_ids(reg, docs)           # R15, R19
def check_refs(reg, docs)          # R16
def check_facts(reg, docs)         # R18, R21
def check_copies(reg, docs)        # R23, R24
def items_in(lst, section)         # -> [Item] found below a section's heading, by the list's kind
def home_items(reg, docs, lst)     # -> (alias, [Item]) in the list's home document; None when its section is unresolved
def section_of(reg, section_id, doc)   # -> the one run of blocks a registered section names; None when not exactly one
def local_id(lst, value, reg)      # -> the form local ids are compared in, a label's capture as its pattern gives it
def occurrences(patterns, blocks)  # -> [Match], overlapping spans merged
def render(reg, texts, copy_id)    # -> str: the raw source lines a copy should hold

# selftest.py
Plant = namedtuple("Plant", "entry outcome note")
def selftest(reg, docs)            # -> [Plant]
def plant_item(reg, docs, lst, item)   # each: -> [(mutated docs, {line or None: label})], or a string: the skip reason
def plant_fact(reg, docs, fact)
def plant_ref(reg, docs, ref)
def plant_copy(reg, docs, copy)

# undrift.py
VERSION = "0.1.0"
def load(register_path, directory) # -> (reg, texts); the only function that opens files
def report(findings)               # -> str
def exit_code(findings)            # -> 0, 1 or 2
def main(argv)                     # -> exit code
```

Lessons taken from the prototype: its parser, register keys and checks all named one document's sections and one
language's words, so nothing was reusable. Its report object was mutated by every check, which is why the checks here
return lists. It counted a fact once per pattern match (R18 corrects this in `occurrences`). It aggregated every moved
question into one finding, which the selftest cannot attribute, so here each finding names exactly one register entry.

## 3. The Markdown block model (R41)

`parse` is one pass over lines, with no inline tree. A document is a flat list of blocks:

| Field | Meaning |
|---|---|
| `kind` | `heading`, `para`, `item`, `row` or `text` |
| `line` | 1-based line where the block starts: evidence (R29) and the cut points for `render` |
| `level` | heading level 1 to 6; for other blocks the nesting depth (0 outside a list, 1 a top-level list item) |
| `n` | position in its list for an ordered item, counted by the parser; `None` otherwise |
| `text` | reflowed to one line, whitespace collapsed, inline markup and link destinations kept: copies compare this |
| `plain` | `text` with emphasis markers and backslash escapes removed and each link reduced to its label |

Every pattern (facts, references, markers, labels) and every key phrase is matched against `plain`, so bold inside a
sentence cannot hide a value. Copies are compared on `text`, so a changed link destination is a difference.

Rules of the parser:

- `heading`: ATX only (`#` to `######`). A setext underline stays in its paragraph until an export needs it.
- `para`: consecutive non-blank lines, joined with one space. A hard line break is reflowed away.
- `item`: a line starting with `-`, `*`, `+`, `1.` or `1)`. Depth comes from indentation against the open lists.
  Lines that continue an item join its text. An indented paragraph after a blank line is a `para` one level deeper,
  so it belongs to the item. `n` follows CommonMark: a list starts at the number its first item carries, and each
  later item at that depth is one more than the one before, whatever digits it carries, so `1. 1. 1.` counts 1, 2, 3.
  A block at that depth or shallower ends the list; the next list starts again from its own first number, so a list
  resumed with `4.` after a paragraph counts on from 4.
- `row`: one table row per block. Cells are trimmed and joined with ` | `; the delimiter row is dropped. The header
  row is a row like any other.
- `text`: a fenced code block, kept verbatim as one block. Anything else the parser does not know (block quote,
  HTML, a rule) falls through as a `para`. Both are still matched and compared.

Two derived notions sit on the flat list, and nothing else does:

- **Section** (`sections`): a heading block and every block up to the next heading of the same or a shallower level.
- **Extent** (`extent`): what belongs to one block. For a heading, its section. For any other block, the following
  blocks with a greater `level`, stopping at a heading. An item is its head block plus its extent, joined as `body`,
  one block's `plain` per line.

How register concepts map onto blocks:

- **Ordered item (`kind = "ordered"`).** Level-1 `item` blocks with `n` set, inside the list's section, across every
  ordered list in it; local id is `n`. Two blocks with one local id are `item-duplicate`, as for labelled items.
- **Labelled item (`kind = "labelled"`).** Any block in the section whose `plain` matches the list's `label` pattern:
  a heading (`### F3. Title`), an item, a paragraph or a table row (`F3 | ...`); local id is the capture.
- **Key-phrase item (`kind = "keyed"`).** The blocks of the list's `shape` (`item`, `heading`, `row` or `para`) at the
  shallowest level present in the section; the item is the one whose body holds the key phrase; local id is its
  register id. The section's own heading is never an item, and neither is a table's first row, its header (a `row`
  whose preceding block is not a `row`). Every other block of that shape is an item, so the section holds only the
  list's items in that shape: an intro paragraph in a `para` list is `item-unregistered`.
- **Status marker.** The list's marker pattern searched in the item's `body`.
- **Reference.** A match of a reference pattern in the `plain` of any block of any document.
- **Fact occurrence.** A merged match span in the `plain` of one block of a document (never of a copy).
- **Copy.** The list of `canon(block)` strings of the copy, against the same list for the source document or section.

Relations: a block belongs to one document. An item is a run of blocks in one section of its list's home document. A
match is a span inside one block. A finding names one register entry, one document, and where it applies one block
(its `line` and `text`).

## 4. The register

One namespace for ids: document aliases, sections, lists, facts, references and copies never share an id, so the
entry in a finding is unambiguous. An item's entry id is `<list>.<local id>`.

```toml
schema_version = 1
documents = ["plan", "summary"]                 # plan.md, summary.md beside the register, or in --dir (R8)
date_order = "dmy"                              # R11: numeric dates are day first; omit and {date} skips them
months = [                                      # R11: words per month; omit and {date} skips month-word dates
  ["january", "jan"], ["february", "feb"], ["march", "mar"], ["april", "apr"], ["may"], ["june", "jun"],
  ["july", "jul"], ["august", "aug"], ["september", "sep"], ["october", "oct"], ["november", "nov"],
  ["december", "dec"],
]

[[section]]                                     # R43: everything else names the section by id
id = "open-questions"
doc = "plan"
heading = "Open questions"                      # a string, or `prepare` raises `ConfigError`

[[section]]
id = "assumptions"
doc = "plan"
heading = "Working assumptions"

[[list]]                                        # R15, ordered: local id is the position
id = "questions"
section = "open-questions"
kind = "ordered"
items = [
  { id = 1, key = "refund window" },
  { id = 2, key = "cut-over date", status = "answered", value = "2026-11-03" },
]
[list.marker]                                   # absent on an item with no status; a `value` needs both
status = "answered"                             # a status and a marker that captures, or `prepare` raises
phrase = "Answered {date}:"
match = [{ text = "Answered 2026-11-03: the 14th.", captures = "2026-11-03" }]

[[list]]                                        # labelled: local id is what the label pattern captures
id = "findings"
section = "review-findings"                     # (its [[section]] omitted here)
kind = "labelled"
items = [{ id = "F1", key = "duplicate webhook" }, { id = "F2", key = "retry budget" }]
[list.label]
regex = '^(F\d+)\.'
match = [{ text = "F3. Retries are unbounded", captures = "F3" }]
reject = ["Figure 3. Retries"]

[[list]]                                        # R19: decisions are a keyed list; local id is the register id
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

[[reference]]                                   # R16: bound to exactly one list
id = "cites-question"
list = "questions"
phrase = "question {id}"
match = [{ text = "see question 2 above", captures = "2" }]

[[fact]]                                        # R18
id = "payment-deadline"
value = "30"
in = { plan = 2, summary = 1 }                  # minimum occurrences per document; others have none
[[fact.pattern]]
phrase = "within {value} days"
match = [{ text = "Invoices are paid within 30 days.", captures = "30" }]
[[fact.pattern]]
regex = 'deadline of (\d+) days'
match = [{ text = "a deadline of 30 days", captures = "30" }]
reject = ["a deadline of several days"]

[[fact]]                                        # R21: retired wording, no value, no occurrences allowed
id = "old-provider-name"
retired = true
[[fact.pattern]]
phrase = "Acme Pay"
match = [{ text = "through the Acme Pay gateway" }]

[[copy]]                                        # R23: read from ticket.md
id = "ticket"
of = "plan"
section = "open-questions"                      # omit to copy the whole document
[[copy.rule]]                                   # applied in order to both sides
regex = '\\([_*#])'
replace = '\1'
match = [{ text = 'snake\_case', gives = "snake_case" }]
```

Pattern semantics, fixed in `compile_pattern` and documented in `register-schema.md`:

- A `phrase` is literal text, case-insensitive, with any run of whitespace matching any run of whitespace, bounded
  by `(?<!\w)` and `(?!\w)` so it holds on word boundaries even when the phrase ends in punctuation.
- A phrase holds at most one placeholder: `{id}` is a token that starts on a digit (`2`, `2.1`, `2a`; an id such as `F3`
  needs a regex), `{value}` is a token holding a word character plus space-grouped digit triplets (`1 000`), `{date}` is
  an ISO date, a numeric date (`3.11.2026`, `3/11/2026`) when `date_order` is set, or day, month word, four-digit year
  when `months` is set. Years always have four digits.
- A `{date}` capture goes through `norm_date` before any comparison: numeric dates are read in `date_order`, month
  words are looked up in `months` regardless of case, and the result is `YYYY-MM-DD`. A register `value` compared
  with a `{date}` capture must itself be an ISO date, or `prepare` raises `ConfigError`. A date that does not exist
  (`31.02.2026`) is compared as written and so mismatches.
- A `{value}` capture's edge brackets, quotes and punctuation (Unicode categories Ps, Pe, Pi, Pf and Po, except
  characters named "... SIGN", so `%` stays) are trimmed, on the captured and on the expected side alike.
- A `regex` is used as written and has exactly one capture group, or none for retired wording and plain markers. Its
  capture is compared through `norm_value` only, never `norm_date`.
- `match` entries must match, and capture `captures` where given. `reject` entries must not match, and a regex
  needs at least one. A rule's `match` entries must produce `gives`. Any failure is a `ConfigError` (R12).
- A key phrase is a phrase with no placeholder.

## 5. The checks and the selftest

`check(reg, docs)` concatenates five functions of the same two arguments. None of them reads the others' output.
Every capture is compared through `register.capture`, and the expected side through the same helper, never raw. The
one exception is a citation of a keyed list: each key phrase is searched in the citation's capture, a containment test.
`check_ids` and `check_refs` both call `items_in`; documents are small, so nothing is cached. A list or copy whose
section did not resolve is skipped by the other checks, so a missing section is reported once.

- `check_sections` reads each `[[section]]`, `sections(docs[doc], heading)`. Findings: `section-missing`,
  `section-ambiguous` (config).
- `check_ids` (R15, R19) reads each list, `items_in`. Findings: `item-missing`, `item-moved`, `item-unregistered`,
  `item-duplicate`, `item-status`, `item-value` (error); `key-ambiguous` (config). `items_in` reads the blocks below
  the section's heading and gives each item the local id as found and its index in those blocks; the checks hold
  items with the index moved into the document and the id through `register.capture` (by the label pattern if any).
- `check_refs` (R16) reads each reference pattern over every document block. Findings: `ref-broken`, `ref-ambiguous`
  (error).
- `check_facts` (R18, R21) reads each fact, `occurrences` per document. Findings: `fact-mismatch`, `retired-back`
  (error); `fact-thin` (warning).
- `check_copies` (R23, R24) reads each copy, `canon` of both sides after the rules. Findings: `copy-stale` (error),
  one per differing block.

- **Ids.** For each registered item: no item with that local id is `item-missing`; an item at that id whose body
  lacks the key phrase is `item-moved`; either note says which item holds the phrase now, or that none does. An
  item found in the document with no register entry is `item-unregistered`. A label or reference group that took no
  part in its match reads as the empty id, which no register entry holds. In an ordered or labelled list, a local
  id held by two or more blocks is one `item-duplicate` per extra block, and the first block in document order is the
  item the other checks use. A key phrase held by two items is one `key-ambiguous` per extra item, at that item. A
  keyed item is found by its key phrase, so it never moves: it is there, missing, or there twice (`key-ambiguous`),
  and a shape block holding no registered key phrase is `item-unregistered` on the list's id. Marker presence against
  `status` is `item-status`; a captured value against `value` is `item-value`; both are read only on an item that
  holds its key phrase, since a moved item's marker belongs to another entry. R19 adds no code.
- **References.** Citations are read in documents only, never in a copy, and the capture resolves against the bound
  list's items as found in its home document. For ordered and labelled lists it must equal a local id, both sides
  through the reference pattern. For a keyed list it must contain exactly one item's key phrase. No target
  is `ref-broken`; more than one is `ref-ambiguous`, as is one span matched by patterns bound to different lists:
  overlapping spans count as one, and each of those patterns gets the finding. A citation of a list whose section
  did not resolve is skipped.
- **Facts.** `occurrences` collects every pattern's matches per block, sorts them and merges overlapping spans, so
  two patterns on one sentence count once and two statements in one paragraph count twice. A merged occurrence keeps
  the capture and pattern of its first match, and a wrong capture in any of its matches raises the finding. Each
  occurrence whose normalized capture differs from the value is `fact-mismatch`. A count below a document's minimum
  is `fact-thin`, and its note lists the lines that did match. A retired fact has no value and a maximum of zero: any
  occurrence is `retired-back`. Copies are not scanned.
- **Copies.** Source blocks are the whole document or one section, heading included. On both sides the copy's
  rules are substituted in order in each block's `text`, and only then does `canon(block)` add the kind, so a rule
  never reaches the kind and `^` is the start of the block's text, as in the rule's examples. The two lists of
  canon strings are aligned by `difflib.SequenceMatcher(None, source, copy, autojunk=False)`. `autojunk` stays
  off because on 200 or more blocks it drops strings that repeat often (empty table rows, "TBD" items) from the
  alignment and misreports the blocks around them. Every block outside an equal run is one `copy-stale` finding
  whose note is "only in the copy" or "only in the source" and the block's kind in brackets, as in "only in the
  copy (item)", so a block whose kind alone changed does not print two identical findings.
  Both name the copy's alias as their document: a copy-side block gives its line and `text`, and a source-side block
  its `text` and no line, because its line belongs to the source's file. The rules change only what is compared, so
  the `text` shown is the block as written.
  `canon` writes a kind prefix and the `text`, never `n`, so one inserted item does not make the rest differ, and
  never `level`, so a destination that nests the section under its own heading or flattens a list does not make
  every block stale (owner decision 14).
  `render` cuts the raw lines of the same source range from the text, unnormalized: a whole document is its text as
  read, and a section runs from its heading's line to the line before the next block, its closing blank lines
  replaced by one newline. `render` raises `ConfigError` for an id that is no copy, and for a section that does not
  resolve to exactly one.

**Selftest (R36)** is `check` run again on mutated inputs. No file is written: the copies are in-memory values.

```python
def selftest(reg, docs):
    base = set(check(reg, docs))
    for entry, runs in plants(reg, docs):                     # one per item, fact, reference and copy
        if isinstance(runs, str):                             # the reason no mutation applies
            yield Plant(entry, "skipped", runs)
            continue
        lost = [label for mutated, wanted in runs             # a run: mutated docs and the errors it must add
                for line, label in wanted.items() if not names(set(check(reg, mutated)) - base, entry, line)]
        yield Plant(entry, "missed" if lost else "caught", ...)
```

An entry is planted in one or more runs, each a `check` of its own on documents mutated from the unmutated ones: one
run per item, per reference and per copy, and one per pattern of a fact. A run names what must come of it: a new
finding of severity `error` that names the entry, at any line or, for a copy, at the line of each planted block. A
warning never fails a check, so the `fact-thin` a vanished occurrence raises catches nothing. The entry is `caught`
only when every run gave all it must, and its note lists the codes. Otherwise it is `missed`, and its note names the
first thing that gave no new error: this item, this reference, the fact pattern by its `phrase` or `regex` text, or
the copy's line. A mutator returns new lists, so the caller's documents stay as parsed. The item plant removes blocks
and the retired plant appends blocks. The other plants rewrite one field, the one their check reads: `plain` for a
fact or a reference, `text` for a copy.

- **item.** Remove the item from its document: its head block and that block's extent, because a child block left
  behind would join the item before it. Blocks keep the `n` the parser gave them, so only that entry reports
  `item-missing`. A `caught` item proves the list reads that item (its presence), not that its marker is live.
- **fact.** One run per pattern that has an occurrence, so a blind pattern cannot hide behind a live one. In the
  pattern's own first match that captured a value, in document order, change the captured text in `plain`: the last
  digit goes up by one, or a value with no digit is reversed. A 9 goes to 0, so the value keeps its length. A pattern
  with no such match gets no run and does not fail the fact. A retired fact has no occurrence, so each of its patterns
  gets a run in which that pattern's first `match` example is parsed as a document would be and appended to the first
  document. Attribution is by the fact's id: a run is also caught when another pattern of the fact reports the plant.
- **reference.** In the first block where the pattern matches, replace the capture in `plain` with an id no item of
  the bound list holds: for ordered and labelled lists the capture with `0` appended until no local id equals it
  (`2` becomes `20`), for a keyed list the word `undrift`. At least one `0` is appended, so a citation that was
  already broken still gives a new finding. The expected finding is `ref-broken`. A pattern too narrow to match the
  planted id (`question (\d)` against `20`) is `missed`, which shows the pattern cannot report a citation outside its
  range.
- **copy.** In one run, append a marker word, `undrift`, to the `text` of every fresh block of the copy: every block
  the unmutated check does not already report as `copy-stale` at its line (read from the finding's entry and line). A
  block already stale proves nothing either way. Each planted block must get a new `copy-stale` at its line, so a rule
  that swallows the difference in one block only is `missed`, and the note names the first such line.

A fact none of whose patterns has an occurrence, a fact whose captured text has no digit and reads the same reversed,
a reference pattern with no match in any document, an item the document does not hold, a copy with no fresh block
(empty, or stale in every block, so it cannot be proved until it is refreshed), and an item, reference or copy whose
section did not resolve are `skipped`, each with its reason as the plant's note. They are listed with the other
plants, in register order. A fact pattern that can only match its canonical value (the value written into the regex)
is `missed`, correctly: it could never report a mismatch.

## 6. CLI

```
undrift check    REGISTER [--dir DIR]
undrift render   REGISTER COPY_ID [--dir DIR]       stdout is the payload and nothing else
undrift selftest REGISTER [--dir DIR]
```

`--dir` names the folder holding `<alias>.md` for every document and copy; the default is the register's folder, so a
kept round folder replays as it is (R4, R8). Output of `check`:

```
undrift 0.1.0
register.toml: schema 1, 2 documents, 1 copy

error   item-moved      questions.2        plan:18
    key phrase "cut-over date" is now in item 3
    | Who owns the rollback plan?
error   fact-mismatch   payment-deadline   plan:42
    matched "within 14 days", captured "14", register value "30"
    | Invoices are paid within 14 days of receipt.
error   copy-stale      ticket             ticket:9
    only in the copy (item)
    | Is the sandbox account shared?
warning fact-thin       payment-deadline   summary
    1 occurrence (line 12), minimum 2
config  section-missing assumptions        plan
    no heading "Working assumptions"

3 errors, 1 warning, 1 configuration error
```

Findings are sorted by severity, then document and line. Documents sort by alias, and a finding with no line comes
before the lined ones of its document. Selftest prints the version line, then one line per plant (`caught`, `missed`
or `skipped`, the entry id, and the finding code or the reason), then the three totals:

```
undrift 0.1.0
caught  questions.2        item-missing
missed  payment-deadline   no new error for pattern "deadline of (30) days"
skipped cites-question     matches no citation in any document

1 caught, 1 missed, 1 skipped
```

When the check itself has a `config` finding, selftest still prints its plants, then one line on stderr, and exits 2:
`check` prints what did not resolve.

| Exit | `check` | `selftest` | `render` |
|---|---|---|---|
| 0 | no errors (warnings allowed) | no plant missed (a skipped plant does not fail the run) | printed |
| 1 | at least one error | at least one plant missed | never |
| 2 | `ConfigError` while loading (one message, run stops), or any `config` finding | the same | the same |

## 7. Tests

Reweigh's ADR 0002 carries over almost whole: each path is proved once at the lowest level, the pure modules are
tested table-driven with no file or process, a test drives the production function with expected values written out,
test files import only `support.py`, a passing run prints nothing extra, and a fix lands with a test that failed
before it. What does not carry over: process lifetime, locks, stand-in CLIs and contract tests.

- `test_blocks.py` (pure). R41: one row per construct; the five named fixtures (a reflowed paragraph keeps its
  identity, a changed link destination is detected, a drifted table value is found, `1. 1. 1.` counts 1, 2, 3, a list
  resumed with `4.` counts on); each file in `fixtures/exports/` parses to its written-out block list.
- `test_register.py` (pure). R10 to R12, R43: one row per way a register is refused, and the pattern semantics of
  section 4, including one row per date form `norm_date` reads.
- `test_checks.py` (pure). R37: the clean set in `support.py` gives no finding; then one test per finding code, each a
  single edit to the clean set and the one finding expected.
- `test_selftest.py` (pure). R36: every entry of the clean set is caught, reference patterns included; a swallowing
  rule, a value-only pattern and a reference pattern too narrow for the planted id are missed; the skip cases.
- `test_cli.py` (integration). R8, R28 to R30: `--dir`, the version line, exit 0, 1 and 2, `render` of a section; four
  or five subprocess runs on `examples/round/`.
- `test_repository.py` (repository). One version in both manifests, `VERSION` and the changelog; pure modules import
  only the allowed names; the commands SKILL.md names exist.

The R37 set lives in `support.py` as strings (two documents, one copy, one register), so each test shows the edit that
plants its drift. `examples/round/` is separate and smaller: it teaches, and `test_repository` runs the shipped script
on it. `fixtures/exports/` holds synthetic documents written for the purpose and exported from each claimed platform.
They keep Q1's answer in public; the real exports that passed the gate stay private (R4).

CI (R48), on pull requests and pushes to `main`, Ubuntu, Python 3.11 and the newest release pinned by number:
`uv sync --locked`, `ruff check`, `ruff format --check`, `pytest`. The engine runs on the example inside pytest:
`test_repository` runs `check` and `selftest` on `examples/round/register.toml` and wants exit 0 with nothing
missed or skipped, so the same proof runs before each commit and in CI, on the interpreter under test.
A `v*` tag only checks that it names the plugin's version, as in reweigh.

## 8. Line budget and build order

| Module | Lines | Holds |
|---|---|---|
| `blocks.py` | 145 | `parse` and its line classifiers, inline `plain`, `sections`, `extent`, `canon` |
| `register.py` | 185 | schema and id checks, `compile_pattern`, example runs, `capture`, `norm_value`, `norm_date` |
| `checks.py` | 235 | sections, ids, references, facts, copies and `render`; 224 as built |
| `selftest.py` | 95 | four mutators, the value bump, the plant loop |
| `undrift.py` | 90 | arguments, `load`, `report`, `exit_code`, `main` |
| **Total** | **750** | over the soft cap of about 700 (R45), flagged: see owner decision 14 |

Two requirements are expected to pass the 100-line flag of R44, and the owner pre-approved both: R41 (about 140) and
R15 (about 110 with its share of `check_sections`).

Each increment is one or more commits naming its ids, with ruff and pytest green, and its net lines reported.

- **Step 0** (R34, R47, R48 (part)). Builds: `pyproject.toml`, `uv.lock`, ruff and pytest config, `AGENTS.md`,
  licence, CI running ruff and pytest. Done when CI is green on an empty suite.
- **Step 1** (R41, R49, R5). Builds: `blocks.py`, `dev/dump_blocks.py`, `test_blocks.py`, `markdown-model.md`. Done
  when the owner has read `dump_blocks` output on real exports and the model holds; synthetic exports are committed.
  **Gate: nothing below starts before this.**
- **Step 2** (R8, R9 to R13, R43, R28 to R30 (skeleton)). Builds: `register.py`, `undrift.py` with `check` loading
  everything and printing the version and zero findings. Done when a bad register exits 2 with one message.
- **Step 3** (R18, R21, R29). Builds: `check_facts`, `occurrences`, `report`. Done when fact findings print as in
  section 6.
- **Step 4** (R15, R19). Builds: `check_sections`, `items_in`, `check_ids`. Done when all item finding codes have a
  test.
- **Step 5** (R16). Builds: `check_refs`. Done when broken and ambiguous references are found across documents.
- **Step 6** (R23, R24, R28). Builds: `check_copies`, `render`. Done when a whole-document and a section copy compare
  block by block.
- **Step 7** (R36). Builds: `selftest.py`, the `selftest` command. Done when every entry of the test set is caught.
- **Step 8** (R33, R37, R48). Builds: `examples/round/`, the engine steps in CI. Done when CI runs `selftest` and
  `check` on the example.
- **Step 9** (R27, R31 to R33, Part B). Builds: manifests, marketplaces, `SKILL.md`, references, README limits,
  `HOW-IT-WORKS.md`, ADRs. Done when the plugin installs in Claude Code and Codex.
- **Step 10** (R38). Builds: the seeded round and its scoring. Done when the threshold written before the runs is met.

## 9. Initial ADRs

In reweigh's format: Status, Enforced by, Context, Decision, Consequences, Reconsider if.

- **ADR-0001: A document is a flat list of blocks, and every check reads only that list.** The model of section 3,
  what falls through as plain text, and the platforms whose exports passed the gate. Enforced by `test_blocks`.
- **ADR-0002: Each check is proved once, by one edit to a clean synthetic set.** The test levels of section 7 and
  what was taken from reweigh's ADR 0002. Enforced by review and `test_repository`.
- **ADR-0003: Rules live in pure modules; only `undrift.py` touches files, arguments and the exit code.** The module
  boundary of section 2. Enforced by the import test in `test_repository`.
- **ADR-0004: The register stays the dict TOML gave; values are namedtuples; nothing mirrors the schema.** Why no
  classes, and that the engine never writes TOML. Enforced by review.
- **ADR-0005: The selftest is `check` on mutated blocks, one mutator per kind, compared by set difference.** Why
  findings are hashable values naming one entry each, and why nothing is written to disk. Enforced by `test_selftest`.
- **ADR-0006: A pattern is a phrase with one placeholder or a regex with one group, and always carries examples.**
  The semantics of section 4, including case and whitespace. Enforced by `test_register`.
- **ADR-0007: A release has one version in four places, and only `plugins/undrift/` ships.** Both manifests, `VERSION`
  and the changelog. Enforced by `test_repository` and the tag job.
- **ADR-0008: The engine has a line budget; a mechanism is added when a kept round shows the drift it prevents.**
  R44 to R46 and P5 as standing duties, after reweigh's ADR 0007. Enforced by review and commit bodies.

## 10. Owner decisions

Settled on 2026-12-10, and reflected in REQUIREMENTS.md where they change it.

1. One entry script plus four pure sibling modules in `scripts/` (R31 reworded).
2. Tests and `examples/` live at the repository root; an install holds only the skill and the engine.
3. The selftest mutates parsed blocks in memory and writes nothing (R36).
4. The R49 gate runs on Google Docs' Markdown export and hand-written Markdown first; ClickUp and others follow as
   exports become easy to reach. Synthetic documents exported from those platforms are committed as public fixtures.
5. Three placeholders, fixed as in section 4: `{id}`, `{value}` and `{date}` (ISO, numeric, and day, month word and
   year, with month words from the register; a captured date is compared in ISO, see 14). Everything else is a regex
   (R11). Amended by 14: `{id}`.
6. Phrases and key phrases match regardless of case, with flexible whitespace; regexes match as written (R11).
7. Value normalization removes whitespace only; commas and dots are left alone (R18). Amended by 14: `{value}` edges.
8. A citation of a key-phrase-only item lands when the capture contains exactly one item's key phrase (R16).
9. Reversed by 14: reference patterns get a selftest mutator, and a reference is skipped only when it matches no
   citation or its list's section did not resolve (R36).
10. Matches are printed inside the findings they cause, and a thin-fact warning lists the occurrences found (R29).
11. A section copy includes its heading line (R23).
12. `selftest` exits 0 when no plant was missed, 1 when any was missed, 2 on a configuration error (R30).
13. R41 (about 140 lines) and R15 (about 110) are pre-approved over the 100-line flag of R44. Further overruns are
    still flagged.
14. Review fixes, settled later on 2026-12-10, which take the plan over the R45 soft cap (section 8 holds the
    current total). Flagged here; the owner decides at the first module that overruns its row in section 8.
    - `{date}` captures are converted to ISO before comparison; numeric dates need `date_order`, month-word dates
      need `months`, and register dates are ISO (R11, R18).
    - Ordered lists number as CommonMark does: the first item's number, then position (R41).
    - Reference patterns get a selftest mutator that plants a citation of an id no item holds (R36).
    - Copies are aligned with `autojunk=False`.
    - A local id held by two blocks is `item-duplicate` (R15).
    - `{value}` captures and expected values are both edge-trimmed of brackets, quotes and punctuation.
    - `{id}` starts on a digit, so `question {id}` cannot read "the question is" as a citation, and a suffixed id
      such as `2.1` or `2a` is captured whole and reported as `ref-broken`, never read as item 2. An id that starts
      otherwise needs a regex (amends decision 5).
    - Copies ignore heading level and list depth: `canon` holds a block's kind and text only.
    - register.py's row is 185: `prepare` refuses a non-string heading and an item value no marker can check.
    - The selftest plants once per fact pattern and in every fresh block of a copy, and counts only a new error as
      caught; selftest.py's row is 95, and checks.py's row is 235 now that it is built, so the rows still sum to 750.

    register.py's row was raised after step 2's review fixes.
