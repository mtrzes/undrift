# ADR-0006: A pattern is a phrase with one placeholder or a regex with one group, and always carries examples

- Status: Accepted
- Enforced by: test_register `test_refused`, `test_pattern_semantics`, `test_norm_date`, `test_norm_value`,
  `test_value_example_trimmed_on_both_sides_loads` and `test_date_example_is_compared_in_iso`; test_checks
  `test_citation_of_a_keyed_item` and `test_citation_is_compared_as_its_pattern_normalizes_it`

## Context
Agents write the register's patterns, not people (R11), and all language-specific wording lives in the register
(R13). A pattern an agent writes is tested before it is trusted (P4). A regex is easy to get subtly wrong, and a
pattern over free text never covers every spelling: each added form closes some cases and opens false alarms. So the
pattern language is kept small, and every pattern proves itself on examples from the documents.

## Decision
- A pattern is a `phrase` or a `regex`, never both. A phrase is literal text, matched regardless of case, with any
  run of whitespace matching any other, on word edges. A regex is matched exactly as written.
- A phrase holds at most one placeholder: `{id}`, `{value}` or `{date}`. A regex holds exactly one capture group, or
  none for retired wording and a plain marker. Anything a phrase cannot say is a regex.
- `{id}` starts on a digit. `question {id}` cannot read "the question is" as a citation, and a suffixed id such as
  `2.1` or `2a` is captured whole and reported as broken, never read as item 2. An id that starts otherwise, such as
  `F3`, needs a regex.
- `{date}` always matches ISO dates, numeric dates only when the register sets `date_order`, and day, month word and
  year only when it lists `months`. A captured date is compared as ISO, so a register date is written in ISO.
- Both sides of a comparison take one form. All whitespace is removed, so space-grouped digits compare equal. Commas
  and dots are left alone, since their meaning depends on the language. A `{value}` capture and the value it is
  compared with also lose brackets, quotes and punctuation at their edges. A regex capture is compared as written,
  apart from whitespace (R18).
- A citation of a keyed item lands when its capture contains exactly one item's key phrase (R16).
- Every pattern carries `match` examples, a capturing one at least one example with the value it captures, and a
  regex at least one `reject` example. A copy rule's examples say what each text turns into. The examples run on
  every load, and the first example that fails stops the run with exit 2 (R12).

The forms are spelled out in
[register-schema.md](../../plugins/undrift/skills/undrift/references/register-schema.md#patterns), and what that
page leaves out in [HOW-IT-WORKS.md](../../plugins/undrift/HOW-IT-WORKS.md#patterns-and-comparison).

## Consequences
`1,000` does not equal `1000`. A date written month first in words, or with a two-digit year, needs a regex and is
then compared as written. The examples are matched as written while documents are matched without their markup, so a
pattern that reads Markdown markers passes its examples and is dead. The selftest
([ADR 0005](0005-selftest-is-check-on-mutated-blocks.md)) reports such a retired pattern as missed, and a fact whose
patterns are all such as skipped. A rewording that no pattern matches is not found at all, only counted missing where
the fact has a minimum (R27). Two malformed regexes end in a traceback, not in a message; "Known limits" in
HOW-IT-WORKS.md names them.

## Reconsider if
Kept rounds show agents writing the same regex again and again for a shape a fourth placeholder would cover, or a
language whose numbers or dates the three placeholders cannot read.
