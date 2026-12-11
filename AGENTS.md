# Agent rules (undrift)

## Before you change

| Area | Read first | Enforced by |
|---|---|---|
| the block model | [ADR 0001](docs/adr/0001-flat-block-model.md) | `test_blocks` |
| the register schema | [ADR 0004](docs/adr/0004-register-is-the-toml-dict.md) | `test_register` |
| a pattern or placeholder | [ADR 0006](docs/adr/0006-patterns-carry-examples.md) | `test_register` |
| a check or finding code | [HOW-IT-WORKS](plugins/undrift/HOW-IT-WORKS.md#the-checks) | `test_checks` |
| the selftest | [ADR 0005](docs/adr/0005-selftest-is-check-on-mutated-blocks.md) | `test_selftest` |
| module boundaries | [ADR 0003](docs/adr/0003-module-boundaries.md) | `test_repository` |
| tests or CI | [ADR 0002](docs/adr/0002-test-architecture.md) | review |
| a release, or what ships | [ADR 0007](docs/adr/0007-releases-and-what-ships.md) | `test_repository` |
| engine size, a new mechanism | [ADR 0008](docs/adr/0008-line-budget.md) | review |

Run `uv run ruff check`, `uv run ruff format --check` and `uv run pytest` before each commit.

## Rules

- [REQUIREMENTS.md](REQUIREMENTS.md) is the contract, the ADRs in [docs/adr/](docs/adr/) are the design, and
  [HOW-IT-WORKS.md](plugins/undrift/HOW-IT-WORKS.md) is the home of behaviour: a change to behaviour updates it in the
  same commit.
- Deterministic code reads exact tokens and structure; judgement about language goes to a model or the owner.
- Each commit body names the requirement ids it builds and the net production and test lines (R44). About 100 net
  production lines for one requirement stops for the owner, with the count and what the lines buy. The engine has a
  soft cap of about 700 production lines (R45); ADR 0008 says how lines are counted.
- A new function, parameter or constant needs a non-test caller; a parameter only a test passes is refused (R46).
- Only `plugins/undrift/` ships, and its engine is standard library only (R31). Ruff and pytest are dev-only (R47).
- `TODO.md` is local only: it is gitignored and never committed.
- Never rewrite a branch once pushed.
- Ask the owner before changing `AGENTS.md`, an ADR, the CI workflow or the test design.
- Session artifacts (plans, review transcripts, scratch notes) stay out of the repository; what they settled goes in
  the commit message, an ADR or `HOW-IT-WORKS.md`.
