# Changelog

## 0.1.4 - 2026-12-24

- `{value}` reads a space-grouped number whole, so `5 000,50` and `5 000/month` no longer pass as `5 000`, and
  `{value} days` reads `120` in "within 120 days". It no longer takes a word before the number: a register whose
  `fee of {value}` has the example `fee of EUR 100` is now refused, so write `fee of EUR {value}` and the value `100`.
- Fixed: a deleted last table row went unreported when a list right after the table repeated its key phrase.
- Fixed: an unquoted decimal in the register keeps its last zero, so `value = 3.10` is not read as `3.1`.
- `selftest` counts a planted finding that equals one already there, and a `missed` changed fact or reference shows the
  text it planted.
- The skill runs the engine with `python3` where `uv` is missing or cannot start, and fetches each copy once more before
  it pushes, so an edit made there during the round is not overwritten unseen.

## 0.1.3 - 2026-12-23

- The skill is now `undrift:doc-consistency`, so Codex, which lists skills by name only, can tell what it is for. The
  plugin is still called undrift, and "use undrift" works as before. `/undrift:undrift` and `$undrift:undrift` no longer
  work.
- The skill's main file is about a fifth shorter. How to settle the scope and write the first register moved to a
  reference the agent reads when it needs it, `references/bootstrap.md`. The engine is unchanged.

## 0.1.2 - 2026-12-22

- The plugin's README opens with what undrift is for, and gains three prompts to try, a statement of what the plugin
  runs, sends, fetches and writes, and where to get support or report a security problem. The engine is unchanged.
- The descriptions say "edited documents", not "hand-edited": an agent could read the old words as leaving out text it
  edited itself. The skill's description changes with them.
- The plugin has an icon, and its author is named.

## 0.1.1 - 2026-12-22

- Fixed: a copy rule whose `replace` names a group its regex does not have, and a regex whose repeat count is too large
  for Python, are refused with one line and exit 2, not a traceback and exit 1. So are a regex with two charset flags
  and a register nested too deep.
- Fixed: a document alias or an id written as a number (`id = 12`) is refused; it could end a check in a traceback.
- Fixed: a linked image, such as a badge, is read as its alt text; its link's address and title used to stay.
- Fixed: output is UTF-8 whatever the locale, so a finding that quotes a character the locale lacks no longer ends in a
  traceback.
- The known limits now say that a register is trusted input, so read one you did not write before you run it, and how
  reference-style links, footnote marks and indented code are read.

## 0.1.0 - 2026-12-19

The first release: one plugin for Claude Code and Codex, with a skill that runs the procedure and a deterministic
engine in standard-library Python.

- **The register**: a TOML file in your project that holds what the documents cannot say about themselves: item lists,
  repeated facts, references, retired wording, copies held elsewhere, and what is in scope (`[[source]]`,
  `[[excluded]]`). Patterns carry examples that run when the register loads.
- **`check`** reports every place where the documents disagree with the register or with each other: renumbered,
  missing or reworded items, broken citations, a value changed in one place only, retired wording that came back, and
  stale copies. It exits 1 on an error, and 2 on an invalid register or input or on a section or key phrase it cannot
  place.
- **`where`** lists, before an edit, every place the register ties to a fact, an item or one paragraph.
- **`render`** prints the text a copy should hold, to push to its destination.
- **`selftest`** plants a drift in memory for each item, fact, reference and copy in the register and fails when one
  raises no new error.
- **The skill** covers settling the scope, bootstrapping a register, a full editing round, and a single edit outside
  one. It proposes each change and waits for approval; the engine never writes to a document.
- **Assumptions and dependents**: the skill registers sentences that would mislead a reader if an item or fact they
  rest on changed, and carries them through the edit that changes it. The engine does not read these entries.
- **Tested inputs**: hand-written Markdown and Google Docs' Markdown export. No other export is tested yet.
- **Known limit**: a paraphrase that no pattern matches and that triggers no warning goes uncaught.
