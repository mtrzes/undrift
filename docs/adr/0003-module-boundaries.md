# ADR-0003: Rules live in pure modules; only `undrift.py` touches files, arguments and the exit code

- Status: Accepted
- Enforced by: test_repository `test_a_pure_module_imports_only_the_allowed_modules_and_its_pure_siblings`

## Context
[ADR 0002](0002-test-architecture.md) tests the rules with no file and no process, which works only if the rules reach
neither. The selftest ([ADR 0005](0005-selftest-is-check-on-mutated-blocks.md)) runs `check` again on values in
memory, which needs every check to be a function of its arguments. In the prototype every check mutated one shared
report object, which tied the checks to each other and to their order.

## Decision
- The engine is one entry script, `undrift.py`, and four pure sibling modules in `plugins/undrift/scripts/`:
  `blocks.py`, `register.py`, `checks.py` and `selftest.py` (R31).
- The pure modules take text and dicts and return values. They import only `re`, `difflib`, `collections`,
  `unicodedata` and each other. A module joins that list by an edit to this sentence and to the test's allowed set,
  and only if it reaches no file, clock, environment or process.
- `undrift.py` alone parses arguments, reads files, prints and exits. `load`, through `_read`, is the only path that
  opens a file. Nothing imports `undrift.py`: the tests run it as a process and read its `VERSION` from the source.
- Each check takes the prepared register and the parsed documents and returns a list of findings. `check`
  concatenates the five lists and sorts them. No check reads another's output, and nothing is cached between them.
- A pure module reports a configuration failure by raising `ConfigError`. `undrift.py` turns it into one line on
  stderr and exit 2.
- The script declares no dependencies in its header and runs through `uv run --script` on Python 3.11 or later. It
  finds its siblings by putting its own folder on the import path.

## Consequences
A rule change needs only a pure test. The purity is checked by imports only: a call to a built-in such as `open` or
`print` passes the test and is left to review. Two checks read a list's items separately; documents are small, so
the repeated work is accepted.

## Reconsider if
A check must read or write a file of its own (D4's lock file), the engine ships as a package (D16), or running
`check` once per plant becomes slow enough to call for shared state.
