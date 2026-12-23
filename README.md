# undrift

[![Tests](https://github.com/mtrzes/undrift/actions/workflows/tests.yml/badge.svg)](https://github.com/mtrzes/undrift/actions/workflows/tests.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

A deterministic consistency checker for edited documents (plans, specs, decision logs) and the copies of them held
elsewhere, such as a ticket. Before an edit, it lists every place its register ties to the text you are about to change.
After the edit, it catches renumbered items, broken citations, a value changed in one place only, retired wording that
came back, and stale copies.

It ships as one plugin for Claude Code and Codex, whose skill runs the procedure and proposes each fix for your
approval. The engine never writes to a document.

**Status:** version 0.1.3. undrift reads each document as Markdown: hand-written Markdown and Google Docs' Markdown
export are tested, and no other export is yet. undrift checks consistency with the register, not truth: a paraphrase
that no pattern matches and that triggers no warning goes uncaught, before an edit and after it.

## Example

The register is a TOML file in your project that holds what the documents cannot say about themselves. One fact from
[examples/round/register.toml](examples/round/register.toml), abridged:

```toml
[[fact]]
id = "payment-deadline"
value = "30"
in = { plan = 2, summary = 1 }
[[fact.pattern]]
phrase = "within {value} days"
match = [{ text = "Invoices are paid within 30 days.", captures = "30" }]
```

Before an edit, `where examples/round/register.toml payment-deadline` prints every place that states the fact. Change
`summary.md` alone to "within 45 days", and `check examples/round/register.toml` exits 1. Both, without header and
total lines:

```text
fact    payment-deadline   value "30", minimum plan 2, summary 1
    plan:8       matched "within 30 days"
    plan:22      matched "deadline of 30 days"
    summary:3    matched "within 30 days"

error   fact-mismatch   payment-deadline   summary:3
    matched "within 45 days", captured "45", register value "30"
    | Customers still pay within 45 days.
```

`selftest` plants a drift for each item, fact, reference and copy in the register and fails when one raises no new
error.

## Install

The engine needs [`uv`](https://docs.astral.sh/uv/), which fetches Python 3.11 or later, and nothing else.
Without `uv`, Python 3.11 or later runs it too.

```text
/plugin marketplace add mtrzes/undrift            # Claude Code
/plugin install undrift@undrift

codex plugin marketplace add mtrzes/undrift       # Codex
codex plugin add undrift@undrift
```

Without the plugin, run the engine from a checkout. On the unedited example it reports no finding:

```sh
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py check examples/round/register.toml
```

## Documentation

- [Plugin README](plugins/undrift/README.md): commands, options, exit codes.
  [SKILL.md](plugins/undrift/skills/doc-consistency/SKILL.md): the procedure the agent runs.
- [HOW-IT-WORKS.md](plugins/undrift/HOW-IT-WORKS.md): every check, finding code and known limit.
  [REQUIREMENTS.md](REQUIREMENTS.md): the contract and non-goals. [docs/adr/](docs/adr/): the design.
- Evals: [the round](evals/seeded-round/README.md), passed on Claude Code and Codex;
  [an edit in a forty-document project](evals/before-edit-large/README.md), with what `where` did and did not change;
  and [sentences that rest on an assumption](evals/assumptions/README.md), with what is not proved yet.
- [Changelog](CHANGELOG.md). [Apache-2.0](LICENSE).
