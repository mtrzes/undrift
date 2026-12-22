# undrift plugin

Checks hand-edited Markdown documents against a small register in your project and reports every place they disagree
with it or with each other. Your coding agent runs it before an edit, to list every place the register ties to the
text, after the edit and in every editing round, to check, and proposes the fixes; nothing is generated or rewritten.

Both installs below worked on 2026-12-22 from the public repository. Claude Code's was run in its CLI form,
`claude plugin marketplace add mtrzes/undrift` and `claude plugin install undrift@undrift`.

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

## Example prompts

Start your agent in the folder that holds your Markdown documents, and put your own file names and values in place of
the ones here. To try the prompts as they stand, on sample data, copy
[examples/round](https://github.com/mtrzes/undrift/tree/main/examples/round) from the repository and start your agent
in the copy; for the third prompt, delete its `register.toml` and `ticket.md` first.

- **Check what has drifted.** "Use undrift to check these documents against register.toml, and explain each finding."
- **Look before an edit.** "The payment deadline moves from 30 to 45 days. Use undrift to list every place that depends
  on it, then propose the edits and wait for my approval."
- **Start on documents that have no register.** "Set up undrift for plan.md and summary.md: both are in scope. Propose
  the register entries group by group and wait for my answer before you write any."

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

## What the plugin runs, sends and fetches

- **Runs**: one program, the engine in `scripts/`, plain Python source that your agent starts through `uv` with the
  commands above. The plugin has no hook, no MCP server and no background process.
- **Sends**: nothing. The engine opens no network connection, and the plugin collects no data and has no telemetry. It
  reads the register and the files the register names, and prints to your agent, which handles that text as it handles
  any file it reads. When you ask for a round, your agent fetches and pushes copies with its own tools, and pushes one
  only on your go-ahead.
- **Fetches**: no package and no instructions. If your machine has no Python 3.11 or later, `uv` downloads one from its
  own source, once.
- **Writes**: the engine writes to none of your files. `uv` keeps an environment in its cache, and Python may keep
  compiled copies of the scripts in `scripts/__pycache__`. Your agent writes the register, the round folder and the
  edits you approve.

## Registers you did not write

A register is trusted input: it can name any file you can read, and `check` and `render` print from the files it names.
Read a register from someone else before you or your agent run it. The engine runs no code from a register.

## Support and security

Ask a question or report a fault or a security problem in
[GitHub issues](https://github.com/mtrzes/undrift/issues). Issues are public: describe a security problem without a
working exploit, and never paste private document text; a made-up example that shows the same fault is enough.

## References

- [SKILL.md](skills/undrift/SKILL.md), the procedure an agent runs
- [register-schema.md](skills/undrift/references/register-schema.md)
- [markdown-model.md](skills/undrift/references/markdown-model.md)
- [exporting.md](skills/undrift/references/exporting.md), how to export each source to Markdown

Apache-2.0
