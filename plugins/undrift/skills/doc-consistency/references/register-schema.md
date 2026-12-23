# The register schema

The register is one TOML file in the user's project. The engine validates it and runs every example on each load; the
first failure stops the run with exit 2 and one message. Write a regex in single quotes, so a backslash stays one. A
key or table the engine does not know is ignored silently (`[[facts]]`, `stauts`), so copy the names from this page. The
`[[dependent]]` tables are the one exception the engine ignores on purpose: SKILL.md's "Assumptions and dependents"
says what they are, "Dependents" below gives their shape, and only the agent reads them.

## A complete register

```toml
schema_version = 1                              # required, always 1
documents = ["plan", "summary"]                 # aliases: plan.md and summary.md beside the register, or in --dir
date_order = "dmy"                              # or "mdy"; omit it and {date} matches ISO dates only
months = [                                      # 12 lists, January first; omit it and {date} matches no month word
  ["january", "jan"], ["february", "feb"], ["march", "mar"], ["april", "apr"], ["may"], ["june", "jun"],
  ["july", "jul"], ["august", "aug"], ["september", "sep"], ["october", "oct"], ["november", "nov"],
  ["december", "dec"],
]

[[section]]                                     # a section that holds a list or is copied
id = "open-questions"                           # what every other entry names it by
doc = "plan"
heading = "Open questions"                      # its current heading text: a rename is this one edit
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
kind = "ordered"                                # an item's id is its number in the list
items = [                                       # every item, each with a key phrase that must stay in it
  { id = 1, key = "refund window" },
  { id = 2, key = "cut-over date", status = "answered", value = "2026-11-03" },
]
[list.marker]                                   # optional: a pattern with at most one capture
status = "answered"                             # an item with this status must carry the marker; any other must not
phrase = "Answered {date}:"                     # what it captures must equal the item's value
match = [{ text = "Answered 2026-11-03: the 14th.", captures = "2026-11-03" }]

[[list]]
id = "findings"
section = "review-findings"
kind = "labelled"                               # an item's id is what the label captures
items = [{ id = "F1", key = "duplicate webhook" }, { id = "F2", key = "retry budget" }]
[list.label]                                    # required when labelled: a pattern with exactly one capture
regex = '^(F\d+)\.'
match = [{ text = "F3. Retries are unbounded", captures = "F3" }]
reject = ["Figure 3. Retries"]

[[list]]                                        # decisions are a keyed list
id = "decisions"
section = "assumptions"
kind = "keyed"                                  # an item's id is the name given here; order is not checked
shape = "item"                                  # when keyed: the block kind of its items (item, heading, row, para)
items = [
  { id = "single-provider", key = "one payment provider", status = "decided", value = "2026-12-01" },
  { id = "soft-launch", key = "launch to ten percent" },
]
[list.marker]
status = "decided"
phrase = "(decided {date})"
match = [{ text = "One payment provider only (decided 2026-12-01).", captures = "2026-12-01" }]

[[reference]]                                   # citations of one list's items, wherever they stand
id = "cites-question"
list = "questions"
phrase = "question {id}"                        # exactly one capture: the cited item's id
match = [{ text = "see question 2 above", captures = "2" }]

[[fact]]
id = "payment-deadline"
value = "30"                                    # what every occurrence must capture
in = { plan = 2, summary = 1 }                  # optional: the fewest occurrences each named document must hold
[[fact.pattern]]                                # one or more, each with exactly one capture
phrase = "within {value} days"
match = [{ text = "Invoices are paid within 30 days.", captures = "30" }]
[[fact.pattern]]
regex = 'deadline of (\d+) days'
match = [{ text = "a deadline of 30 days", captures = "30" }]
reject = ["a deadline of several days"]

[[fact]]                                        # retired wording: no value, and any occurrence is an error
id = "old-provider-name"
retired = true
[[fact.pattern]]                                # needs no capture
phrase = "Acme Pay"
match = [{ text = "through the Acme Pay gateway" }]

[[copy]]
id = "ticket"                                   # also its alias: the fetched copy is read from ticket.md
of = "plan"
section = "open-questions"                      # optional: omit it to copy the whole document
[[copy.rule]]                                   # optional: substitutions applied in order to both sides
regex = '\\([_*#])'
replace = '\1'
match = [{ text = 'snake\_case', gives = "snake_case" }]
```

## The scope record

Optional tables that say where each guarded document lives and what was left out on purpose. Write them when the user
has decided the scope, and change them only on the user's word.

```toml
[[source]]                                      # at most one per document alias or copy id
alias = "plan"
path = "docs/plan.md"                           # a local Markdown file, relative to the register: read in place
[[source]]
alias = "ticket"
at = "the tracker, ticket 12"                   # anywhere else: the engine never reads it, you export or fetch it

[[excluded]]                                    # left out on purpose, so that no later listing proposes it again
at = "docs/source/"
why = "deprecated Sphinx documentation"
```

A source has a `path` or an `at`, never both. The engine checks the shape of an `[[excluded]]` entry and reads
nothing from it.

Document aliases and the `id` of every section, list, reference, fact and copy share one namespace: a section and its
list need different ids. A finding names an item `<list id>.<item id>`. `doc`, `of` and `in` name documents, not copies.

## Dependents

```toml
[[dependent]]
doc = "plan"                                    # the alias of the document that holds the sentence
quote = "Training ends the Friday before"       # an exact substring of the sentence, found nowhere else
rests_on = ["go-live"]                          # what it rests on: items as list.id, facts by id
```

**Register only what would mislead.** Propose a dependent only if a plausible change of its assumption would leave
a reader who trusts the sentence with a wrong figure, a wrong action or a false belief, and that would matter to a
decision. "The trip costs 900 in all" counts: the fare in it can change. "The low fare was a pleasant surprise"
does not: it goes stale when the fare rises, but nobody decides anything by it. Keep such a sentence out of the
register and out of the unproven observations. This limits what you register, never what you edit: when an edit
makes any sentence false, its correction is part of that edit.

A sentence that rests on another dependent is registered against the assumption underneath. A sentence that rests on
something no entry holds gets that assumption proposed first, as an item or a fact; what cannot be registered goes in
the unproven observations.

## Patterns

A label, a marker, a reference and a fact pattern are patterns: each holds a `phrase` or a `regex`, never both, and
its examples. A `key` is a phrase with no placeholder and no examples. A label, a reference and a fact pattern are
matched against one block's `plain` text at a time ([markdown-model.md](markdown-model.md)). A `key` and a marker are
matched against an item's whole body: the `plain` text of its block and of every block in its extent, one block per
line. A copy rule is not a matcher: it is always a `regex` with a `replace` (with a `phrase` alone it is refused:
`missing regex`), substituted in each block's `text` on both sides before they are compared. That text keeps inline
markup and backslash escapes, and holds no heading `#`, list marker or outer table pipe, so `^` is the start of the
block's own text.

- **`phrase`**: literal text. Case is ignored and any run of whitespace matches any other. It starts and ends on a word
  edge, so `Acme Pay` does not match in `Acme Payments`. It holds at most one placeholder, which is its capture.
- **`regex`**: Python `re`, matched exactly as written: case counts, and there is no word edge unless you write `\b`
  (`of (\d+)` matches inside `proof 12`). It holds one capture group; write any other group as `(?:...)`. Its capture
  is compared after removing whitespace and is never read as a date. In a pattern, use one only where a phrase cannot
  say it; a copy rule has no other form.
- **`{id}`** matches an id that starts on a digit, such as `2` (`2.1` and `2a` are captured whole, so they cite no
  item `2`); an id that starts otherwise, such as `F3`, needs a regex.
- **`{value}`** matches one token that holds a word character, or a space-grouped number with what is attached to it
  (`1 000`, `5 000,50`, `5 000/month`). It takes no word before the number: for `EUR 100`, write `fee of EUR {value}`
  and the value `100`. Brackets, quotes and punctuation are trimmed from the edges of the capture and of the
  register's `value`; a sign (`%`, `#`, a currency) stays. Whitespace is removed, so `1 000` equals `1000`; commas and
  dots stay, so `1,000` does not.
- **`{date}`** matches an ISO date; with `date_order` also `3.11.2026`, `3/11/2026` and `3-11-2026`, read in that
  order; with `months` also `3 November 2026` and `3. Nov. 2026`, in any case. Years have four digits. It is compared
  as `YYYY-MM-DD`, so write the register's `value` that way. A date that does not exist stays as written and mismatches.

## Examples

| Key | Where | Rule |
|---|---|---|
| `match = [{ text = "..." }]` | every pattern, at least one entry | each `text` matches |
| `captures = "..."` in an entry | at least one entry of a capturing pattern | equals the capture, as compared above |
| `reject = ["..."]` | required on a `regex`, optional on a `phrase`, refused on a copy rule | no text matches |
| `gives = "..."` in an entry | every entry of a copy rule | the substitution turns `text` into it |

Take each `text` from the documents. On a pattern with no capture, `captures` is compared with the whole match. A
failing example means the pattern does not do what you meant: fix the pattern, or an example that misquotes.

## Configuration errors

Most messages read `undrift: <entry id>: <what is wrong>` and quote the pattern and example. One about the file, its
TOML or its shape names the file instead, and one about a top-level key names only the key. Those that hide their fix:

| Message | Cause and fix |
|---|---|
| `captures N values; it needs exactly one` | Two placeholders, a second `(...)` group, or a missing capture. |
| `does not match "..."` | A phrase stopped at a word edge, or a regex met another case. |
| `Unescaped '\' in a string` | A regex in double quotes. Use single quotes. |
| `cannot read .../plan.md` | A document or copy has no `<alias>.md` beside the register, or its source's `path` is wrong: export it, fix the path or pass `--dir`. |
| `has the wrong shape` | `[fact]` where `[[fact]]` belongs, or a number where a string belongs. |
