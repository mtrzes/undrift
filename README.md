# undrift

Keep hand-edited documents consistent across editing rounds. Planning documents, specs and decision logs that several
people edit drift with every round: a question gets renumbered and its citations point at the wrong one, a value
changes in one section but not in the four that repeat it, a ticket copy falls behind its source. undrift catches the
drift that can be caught mechanically, so your coding agent can't miss it, and the agent proposes the fixes.

The documents stay the source of truth: nothing is generated or rewritten. A small register in your project lists what
the documents can't say about themselves (which items exist, which facts repeat and their value, which decisions are
made, which wording is retired, which copies exist elsewhere). A deterministic engine reads Markdown exports and reports
every place where the documents disagree with the register or with each other. Every check proves itself: the
selftest plants a drift for each item, fact, reference and copy the register names, and fails when one of them raises
no new error.

**Status:** the engine is built at version 0.1.0 and not released. Still open before the first release: the Codex
install by the short form `mtrzes/undrift`, which can be tried only once the repository is public. The hand-scored eval
ran on 2026-12-11 and 2026-12-12, and both runs with the skill passed
([score sheet](evals/seeded-round/checklist.md#score-sheet)). Hand-written Markdown and Google Docs' Markdown
export are tested: the export passed the parser gate on 2026-12-11 on one real document and on two synthetic ones that
are kept as fixtures. No other platform's export is tested.

[Apache-2.0](LICENSE) · [Changelog](CHANGELOG.md)

## How a round works

Your agent (Claude Code or Codex) runs undrift once per editing round:

1. Fetch each copy from where it lives and check it, so edits made in the copy are seen before anything overwrites it.
2. Check the documents, edit them, update the register for any deliberate change, and check again.
3. Push the copies, fetch them back, and check them once more.

The agent proposes each fix as an edit anchored to the paragraph it changes, and applies only the ones you approve. A
change to an approved register value is shown to you as a before and after, so a typo can't be "fixed" by blessing
it in the register. What the agent notices but can't prove goes in a separate list of unproven observations.

## What it checks

- **Ids:** numbered and named items keep their identity and key phrase, and their status (answered, decided) matches
  the register.
- **References:** every citation of an item, within a document or across documents, lands on an item that exists.
- **Repeated facts:** every occurrence carries the canonical value, and a fact found too rarely raises a warning that
  its wording slipped past the patterns.
- **Retired wording:** a phrase removed in an earlier round doesn't come back.
- **Copies:** a copy of a whole document or one section matches its source, with differences shown block by block.

## Limits

undrift checks consistency, not truth. A paraphrase that matches no pattern and triggers no warning goes uncaught; the
agent's own reading covers the rest.

The engine's own limits, such as what its Markdown parser does not read, are listed under "Known limits" in
[HOW-IT-WORKS.md](plugins/undrift/HOW-IT-WORKS.md).

## Install

Not released yet. undrift is one plugin for Claude Code and Codex, in [plugins/undrift/](plugins/undrift/README.md);
its README has the install commands and how they were tried on 2026-12-11. The engine runs through
[`uv`](https://docs.astral.sh/uv/) on Python 3.11 or later and has no other dependency.

From a checkout, the engine runs on the example round today:

```sh
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py check examples/round/register.toml
```

## Documentation

- [plugins/undrift/README.md](plugins/undrift/README.md): install and commands.
- [SKILL.md](plugins/undrift/skills/undrift/SKILL.md): the round an agent runs, step by step.
- [HOW-IT-WORKS.md](plugins/undrift/HOW-IT-WORKS.md): what the engine does, every finding code and the known limits.
- [REQUIREMENTS.md](REQUIREMENTS.md): the contract, with what is deferred and why.
- [docs/adr/](docs/adr/): the design decisions.
- [examples/round/](examples/round/): two documents, one copy and their register.
- [evals/seeded-round/](evals/seeded-round/README.md): the hand-scored eval of the round procedure (R38).
