# ADR-0005: The selftest is `check` run again on mutated blocks, and a plant counts only by the error it adds

- Status: Accepted
- Enforced by: test_selftest `test_every_entry_of_the_clean_set_is_caught`,
  `test_callers_documents_are_left_as_they_were`, `test_outcome` and the three `test_plant_*` tests; test_cli
  `test_missed_plant_exits_1`, `test_skipped_plant_alone_exits_0` and
  `test_selftest_with_a_missing_section_exits_2_after_the_plants`

## Context
A check that cannot show it would have caught a planted drift does not count as a check (P3). A register entry can
load clean and still be dead: a fact pattern that matches only its registered value, a reference pattern that cannot
read another id, a copy rule that erases every difference. The prototype folded every moved question into one
finding, which a selftest cannot attribute to an entry.

## Decision
- `selftest` is `check` itself, run again on documents with one drift planted. It has no second implementation of any
  check.
- A plant changes parsed blocks in memory and returns new lists. Nothing is written to disk, and the caller's
  documents stay as parsed (R36).
- Every finding names exactly one register entry and is a hashable value. What a plant added is the multiset difference
  between its run's findings and those of the unplanted run.
- A plant is caught only by a new finding of severity `error` that names its entry. A finding the unplanted run
  already had proves nothing, unless the plant adds a second one equal to it, and a warning never fails a check.
- The plants, each the simplest drift its check reads: a registered item is removed with its extent; a fact's
  capture is changed, once per pattern that has an occurrence; a retired pattern's own first example comes back; a
  reference's first citation is pointed at an id no item holds; a copy gets a marker word on every block that is not
  already stale.
- An entry is caught only when all its plants are: every planted pattern of a fact, and every planted block of a
  copy at its own line.
- An entry no plant applies to is listed as skipped with its reason. A skipped entry is unproven, not failed.
- `selftest` exits 0 when no plant was missed, 1 when one was, and 2 on a configuration error (R30).

## Consequences
The selftest proves that an entry is live and not swallowed by normalization. It does not prove that a pattern is
broad enough to match a rewording (R27). Its cost is one `check` per plant, which small documents allow. What a clean
selftest still leaves unproven is listed under `selftest` in
[HOW-IT-WORKS.md](../../plugins/undrift/HOW-IT-WORKS.md#selftest).

## Reconsider if
A dead entry passes the selftest in a kept round, a new check cannot name one entry per finding, or a run per plant
becomes too slow on real documents.
