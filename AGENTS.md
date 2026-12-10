# Agent rules (undrift)

## Before you change

| Area | Read first | Enforced by |
|---|---|---|
| the block model | [ARCHITECTURE](docs/ARCHITECTURE.md) section 3 | `test_blocks` |
| the register schema | [ARCHITECTURE](docs/ARCHITECTURE.md) section 4 | `test_register` |
| a check or finding code | [ARCHITECTURE](docs/ARCHITECTURE.md) section 5 | `test_checks` |
| the selftest | [ARCHITECTURE](docs/ARCHITECTURE.md) section 5 | `test_selftest` |
| module boundaries | [ARCHITECTURE](docs/ARCHITECTURE.md) section 2 | `test_repository` |
| tests or CI | [ARCHITECTURE](docs/ARCHITECTURE.md) section 7 | review |

Run `uv run ruff check`, `uv run ruff format --check` and `uv run pytest` before each commit.

## Rules

- [REQUIREMENTS.md](REQUIREMENTS.md) is the contract and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) the design, until
  the ADRs and `plugins/undrift/HOW-IT-WORKS.md` replace it.
- Deterministic code reads exact tokens and structure; judgement about language goes to a model or the owner.
- Each commit body names the requirement ids it builds and the net production and test lines (R44). About 100 net
  production lines for one requirement stops for the owner, with the count and what the lines buy. The engine has a
  soft cap of about 700 production lines (R45); the plan and its overrun are in ARCHITECTURE section 8.
- A new function, parameter or constant needs a non-test caller; a parameter only a test passes is refused (R46).
- Only `plugins/undrift/` ships, and its engine is standard library only (R31). Ruff and pytest are dev-only (R47).
- `TODO.md` is local only: it is gitignored and never committed.
- Never rewrite a branch once pushed.
- Ask the owner before changing `AGENTS.md`, an ADR, the CI workflow or the test design.
- Session artifacts (plans, review transcripts, scratch notes) stay out of the repository; what they settled goes in
  the commit message, an ADR or `HOW-IT-WORKS.md`.
