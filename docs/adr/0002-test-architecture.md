# ADR-0002: Each check is proved once, by one edit to a clean synthetic set

- Status: Accepted
- Enforced by: review; test_repository `test_engine_passes_on_the_example_round` and
  `test_seeded_round_opens_with_the_report_its_key_expects`; `.github/workflows/tests.yml` runs ruff check, ruff
  format check and pytest on pull requests and on pushes to `main`, on Ubuntu with Python 3.11 and 3.15

## Context
Findings must be deterministic and self-proving (P3), and the public repository can hold no real document (R4). Four
of the engine's five modules are pure ([ADR 0003](0003-module-boundaries.md)), so almost every behaviour can be proved
without a file or a process. Each path is proved once, at the lowest level that can prove it.

## Decision
- `tests/support.py` holds the clean set as strings: two documents, one copy and one register that agree in every
  entry (R37). `check` on it gives no finding, and `selftest` catches every entry.
- A finding code is proved by one edit to the clean set and the one finding it must cause, written out in full. The
  edit stands in the test, so the test shows the drift it plants.
- The pure modules are tested table-driven, with no process and no file but the export fixtures `test_blocks` reads:
  `test_blocks`, `test_register`, `test_checks` and `test_selftest`.
- `test_cli` runs the shipped script as a process, in a temporary folder written from the clean set. It proves only
  what needs a file or a process: `--dir`, a source's `path` read in place, the version line, the exit codes, the
  messages on stderr, what `render` and `where` print, and that `--no-copies` and `where` read no copy.
- `test_repository` reads the repository's own files by exact structure (JSON, a syntax tree, a link target, a
  word), never by wording.
- A test drives the production function, and its expected values are written out, not read from the engine.
- Test files import only `support.py`, never each other.
- A fix lands with a test that failed before it. A test that repeats what another proves is deleted.
- A passing run prints nothing beyond the runner's summary.
- pytest and ruff are dev-only tools, set up in the root `pyproject.toml` and `uv.lock`. The code is untyped and
  there are no pre-commit hooks: `ruff check`, `ruff format --check` and `pytest` are run before each commit (R47).
- `examples/round/` is separate from the clean set and smaller: it teaches (R33). `test_repository` runs the shipped
  script's `check` and `selftest` on it and wants exit 0 with nothing missed or skipped. The workflow has no engine
  step of its own: the proof runs inside pytest, before each commit and in CI, on the interpreter under test (R48).
- `evals/seeded-round/` is the hand-scored eval of the round procedure (R38): a synthetic project with planted drift,
  the operator's answers, and a checklist with the pass threshold. `test_repository` holds its opening report to the
  one the checklist was written for; the runs themselves are scored by hand and kept outside the repository.
- `evals/before-edit-large/` is the eval of an edit (R53): a clean synthetic project too large to read whole, three
  edit tasks, and answer-key registers. A script generates forty documents, their register and the keys from one
  content file, and proves each key with the engine. A run is scored by the engine's totals under the key and under
  the run's own register, never by what the agent wrote. Besides its full key, a task has one key per class of place
  (a spelling, a value split across a line break, a place no pattern reads, a place the task must leave alone), so
  the engine's totals say which kind of place a run missed. The runs are kept outside the repository; the result
  tables are in the eval's README.
- `evals/assumptions/` is the eval of assumptions and their dependents (R61), in two stages: one asks which sentences
  rest on an assumption, the other gives edits that change one. Scripts seed the projects and score both stages, the
  edits with the engine. The two arms that register dependents stand at the tags `eval/assumptions-v0` and
  `eval/assumptions-vmin`. The runs are kept outside the repository; the results are in the eval's README.

## Consequences
Most changes need only a pure test, which runs in milliseconds. The clean set is shared, so a change to it moves the
expected values of many tests. The example is run through the test's own Python, not through `uv run --script` as a
user runs it. Only Linux is tested (R48).

## Reconsider if
The suite runs too long to be run before every commit, a defect escapes on a path no test owns, a user reports a
break on another platform or Python version, or the round procedure regresses in a way only an automated eval would
catch (D13).
