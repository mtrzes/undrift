# undrift plugin

Checks hand-edited Markdown documents against a small register in your project and reports every place they disagree
with it or with each other. Your coding agent runs it before an edit, to list every place the register ties to the
text, after the edit and in every editing round, to check, and proposes the fixes; nothing is generated or rewritten.

Both installs below worked on 2026-12-11. Claude Code's was run in its CLI form,
`claude plugin marketplace add mtrzes/undrift` and `claude plugin install undrift@undrift`. The repository was private
then, so Codex's first line was run with the SSH address,
`codex plugin marketplace add git@github.com:mtrzes/undrift.git`; the `mtrzes/undrift` short form was not tried in
Codex.

## Requirements

`uv`. It fetches Python 3.11 or later by itself. The engine uses only the standard library and has no lock file.

## Install

Claude Code:

```text
/plugin marketplace add mtrzes/undrift
/plugin install undrift@undrift
```

Codex:

```sh
codex plugin marketplace add mtrzes/undrift
codex plugin add undrift@undrift
```

Restart the app to load the skill.

## Commands

The skill runs the engine as

```sh
uv run --no-project --no-config --script <plugin>/scripts/undrift.py check REGISTER [--dir DIR] [--no-copies]
uv run --no-project --no-config --script <plugin>/scripts/undrift.py render REGISTER COPY_ID [--dir DIR]
uv run --no-project --no-config --script <plugin>/scripts/undrift.py selftest REGISTER [--dir DIR] [--no-copies]
uv run --no-project --no-config --script <plugin>/scripts/undrift.py where REGISTER TARGET [--dir DIR]
```

- `check` reports every finding in the documents the register names.
- `render` prints the source text a copy should hold, to push to its destination.
- `selftest` plants a drift for each item, fact, reference and copy in the register, and fails when one of them
  raises no new error.
- `where` prints, before an edit, every place the register ties to a fact, an item or one paragraph.
- `--no-copies`, on `check` and `selftest`, reads the documents only and no copy file, for an edit outside a round.

`--dir` names the folder holding the exports when it is not the register's folder, and every alias is then read from
`<alias>.md` in it. Without it, a document or copy whose `[[source]]` entry has a `path` is read where it lives, with no
export.

`check` and `selftest` exit 0 when clean and 1 on an error or a missed plant. Every command exits 2 when the register
or an input is invalid or the run was incomplete. [HOW-IT-WORKS.md](HOW-IT-WORKS.md) has the exit codes in full, the
report's layout, every finding code and the known limits.

## What it does not catch

A paraphrase that triggers no warning goes uncaught. The engine matches exact values and wording, not meaning.

## Registers you did not write

A register is trusted input: it can name any file you can read, and `check` and `render` print from the files it names.
Read a register from someone else before you or your agent run it. The engine writes no file and runs no code from a
register.

## References

- [SKILL.md](skills/undrift/SKILL.md), the procedure an agent runs
- [register-schema.md](skills/undrift/references/register-schema.md)
- [markdown-model.md](skills/undrift/references/markdown-model.md)
- [exporting.md](skills/undrift/references/exporting.md), how to export each source to Markdown

Apache-2.0
