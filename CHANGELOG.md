# Changelog

## Unreleased

- Project scaffold: license, dev tooling (pytest, ruff), CI and agent rules.
- Markdown block parser (`blocks.py`), the `dev/dump_blocks.py` gate tool and the block-model reference for agents.
- Register loading (`register.py`): schema, id and cross-reference checks, pattern compilation with example runs,
  `{date}` normalization; `undrift.py check` loads a register and its documents and exits 2 on a configuration error.
- Plugin manifests for Claude Code and Codex, both marketplaces, the plugin README and the exporting guide.
- Fact checks (`checks.py`): `fact-mismatch`, `fact-thin` and `retired-back`, with overlapping pattern matches counted
  as one occurrence; `undrift.py check` prints each finding with its match and paragraph, and exits 1 on an error.
- The round skill (`SKILL.md`), the register schema reference, the example round in `examples/round/` and the
  repository checks (one version, engine imports, links in `SKILL.md`).
- Section, item id and reference checks: `section-missing`, `section-ambiguous`, `item-missing`, `item-moved`,
  `item-unregistered`, `item-duplicate`, `item-status`, `item-value`, `key-ambiguous`, `ref-broken`, `ref-ambiguous`.
  `{id}` starts on a digit, so a suffixed id such as `2.1` is a broken reference, never item 2.
- Copy checks (`copy-stale`, aligned block by block, ignoring heading level and list depth) and
  `undrift.py render`, which prints the text a copy should hold.
- Mutation selftest (`selftest.py`, `undrift.py selftest`): drift planted in memory per item, fact pattern, reference
  and fresh copy block, each entry reported `caught`, `missed` or `skipped` with its reason; exit 1 when one is missed.
- The engine's `check` and `selftest` run on the example round in the test suite, so CI proves the shipped example.
- `HOW-IT-WORKS.md` in the plugin: the commands, the report, every finding code, the selftest and the known limits.
  The design decisions are in `docs/adr/`.
- The parser reads through quote markers, so `> 1. text` is an ordered item: one real Google Docs export passed the
  parser gate (R49) with every list inside a quoted run.
- Fixed: a list item indented less than the text of the item above it no longer takes the numbered items after it
  into its own text. It is read as CommonMark reads it, as the list's next item or the start of a new list.
- Two synthetic Google Docs exports are parser fixtures (`tests/fixtures/exports/google-docs*.md`), which makes Google
  Docs' Markdown export the first claimed platform (R5, R49).
- The seeded-round eval ran on Claude Code and Codex and both passed (R38). After it, `SKILL.md` says four things more
  plainly: a renumbered list is restored and renumbering the register is offered only with a warning, an edit changes
  only what its finding needs, the go-ahead to push is asked after the edits, and the register diff in the findings
  note is made again after a late register change.
- The scope record: `[[source]]` says where a document or a copy lives, and a local `path` is read in place, so a
  check runs on the working tree; `[[excluded]]` records what was left out and why. `--dir` still reads every alias
  from one folder.
- `undrift.py where REGISTER TARGET` prints what the register ties to a fact, an item or a place (`alias:line`) before
  an edit: every occurrence of each fact, each item with every citation that lands on it, and the copies that hold
  each place. It lists nothing, and exits 2, while a registered section does not resolve. `--no-copies`, on `check`
  and on `selftest`, reads the documents only and no copy file.
- `SKILL.md` gains two procedures: "Scope", where the agent lists what a source holds and the user decides what is
  guarded, and "Before an edit", the lookup with `where`, the reading for what is not registered, and the check
  after, in a round or for a single edit outside one.
- `SKILL.md` gains "Assumptions and dependents": a sentence true only while a registered item or fact holds is kept in
  the register as a `[[dependent]]` table, which the engine does not read, and when an edit changes that item or fact,
  the agent edits, justifies or drops each dependent resting on it (R57, R58, R60). The assumptions eval chose this over
  listing dependents with `where` (R61). Only a sentence that would mislead a reader once it is out of date is
  registered (R57).
