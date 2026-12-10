# undrift

Keep hand-edited documents consistent across editing rounds. Planning documents, specs and decision logs that several
people edit drift with every round: a question gets renumbered and its citations point at the wrong one, a value
changes in one section but not in the four that repeat it, a ticket copy falls behind its source. undrift catches the
drift that can be caught mechanically, so your coding agent can't miss it, and the agent proposes the fixes.

The documents stay the source of truth: nothing is generated or rewritten. A small register in your project lists what
the documents can't say about themselves (which items exist, which facts repeat and their value, which decisions are
made, which wording is retired, which copies exist elsewhere). A deterministic engine reads Markdown exports and reports
every place where the documents disagree with the register or with each other. Every check proves itself: the
selftest plants a drift for each register entry and fails if no finding appears.

**Status:** requirements only; nothing is built yet. See [REQUIREMENTS.md](REQUIREMENTS.md).

Apache-2.0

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

## Install

Not released yet. It will ship as one plugin for Claude Code and Codex, with the engine run through
[`uv`](https://docs.astral.sh/uv/) on Python 3.11 or later.
