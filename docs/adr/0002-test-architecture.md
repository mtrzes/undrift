# ADR-0002: Each check is proved once, by one edit to a clean synthetic set

- Status: Accepted
- Enforced by: review; `.github/workflows/tests.yml` runs ruff check, ruff format check and pytest on pull requests
  and on pushes to `main`, on Ubuntu with Python 3.11 and 3.15

## Context
Findings must be deterministic and self-proving (P3), and the public repository can hold no real document (R4). Four
of the engine's five modules are pure ([ADR 0003](0003-module-boundaries.md)), so almost every behaviour can be proved
without a file or a process. reweigh's ADR 0002 is the model: each path is proved once, at the lowest level that can
prove it.

## Decision
- `tests/support.py` holds the clean set as strings: two documents, one copy and one register that agree in every
  entry (R37). `check` on it gives no finding, and `selftest` catches every entry.
- A finding code is proved by one edit to the clean set and the one finding it must cause, written out in full. The
  edit stands in the test, so the test shows the drift it plants.
- The pure modules are tested table-driven, with no file and no process: `test_blocks`, `test_register`,
  `test_checks` and `test_selftest`.
- `test_cli` runs the shipped script as a process, in a temporary folder written from the clean set. It proves only
  what needs a file or a process: `--dir`, the version line, the exit codes, the messages on stderr, and what
  `render` prints.
- `test_repository` reads the repository's own files by exact structure (JSON, a syntax tree, a link target, a
  word), never by wording.
- A test drives the production function, and its expected values are written out, not read from the engine.
- Test files import only `support.py`, never each other.
- A fix lands with a test that failed before it. A test that repeats what another proves is deleted.
- A passing run prints nothing beyond the runner's summary.
- pytest and ruff are dev-only tools, set up in the root `pyproject.toml` and `uv.lock`. The code is untyped and
  there are no pre-commit hooks: `ruff check`, `ruff format --check` and `pytest` are run before each commit (R47).
- `examples/round/` is separate from the clean set and smaller: it teaches (R33).

## Consequences
Most changes need only a pure test, which runs in milliseconds. The clean set is shared, so a change to it moves the
expected values of many tests. The workflow does not run the shipped script on `examples/round/` (R48), and no test
does: until one does, the example is kept clean by hand. Only Linux is tested (R48).

## Reconsider if
The suite runs too long to be run before every commit, a defect escapes on a path no test owns, a user reports a
break on another platform or Python version, or the round procedure regresses in a way only an automated eval would
catch (D13).
