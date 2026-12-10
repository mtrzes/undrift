# undrift plugin

Checks hand-edited Markdown documents against a small register in your project and reports every place they disagree
with it or with each other. Your coding agent runs the check once per editing round and proposes the fixes; nothing is
generated or rewritten.

**Not released yet.** The install commands below work once the first release is tagged.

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
uv run --no-project --no-config --script <plugin>/scripts/undrift.py check|render|selftest REGISTER [--dir DIR]
```

- `check` reports every finding in the documents the register names.
- `render` prints the source text a copy should hold, to push to its destination.
- `selftest` plants a drift for each register entry and fails if no finding appears.

`--dir` names the folder holding the exports when it is not the register's folder.

| Exit code | `check` | `selftest` | `render` |
|---|---|---|---|
| 0 | completed, no errors | every plant was caught | printed |
| 1 | found errors | a plant was missed | never |
| 2 | register or inputs invalid, or run incomplete | the same | the same |

## What it does not catch

A paraphrase that triggers no warning goes uncaught. The engine matches exact values and wording, not meaning.

## References

- [register-schema.md](skills/undrift/references/register-schema.md)
- [markdown-model.md](skills/undrift/references/markdown-model.md)
- [exporting.md](skills/undrift/references/exporting.md), how to export each source to Markdown

Apache-2.0
