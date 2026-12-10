# ADR-0004: The register stays the dict TOML gave; values are namedtuples; nothing mirrors the schema

- Status: Accepted
- Enforced by: review; test_register `test_prepare_compiles_every_pattern_in_place` (`prepare` returns the dict it
  was given) and test_selftest `test_callers_documents_are_left_as_they_were`

## Context
The register is a TOML file an agent writes and a person approves (R10, R40). Its schema is documented once, in
[register-schema.md](../../plugins/undrift/skills/undrift/references/register-schema.md), and enforced once, in
`register.prepare`. A set of classes that repeats the schema would be a third statement of it. The standard library
reads TOML and cannot write it.

## Decision
- The register is the dict `tomllib` returns. `prepare` validates it and returns the same dict, changed in place:
  each pattern table, each copy rule and each item's key phrase gains its compiled pattern as `rx`. No class mirrors
  the schema.
- A key or table `prepare` does not read is left alone and not refused.
- Blocks, findings, matches, items and plants are `collections.namedtuple` values. They are immutable, compare by
  value and print readably in a failing test, and `_replace` is the whole mutation mechanism.
- Findings, blocks, items and plants also hash by value, which the selftest's set difference needs
  ([ADR 0005](0005-selftest-is-check-on-mutated-blocks.md)). A match carries its pattern table, a dict, so it is
  compared and never hashed.
- Parsed documents are `{alias: [Block]}`, for documents and copies alike. The register says which alias is which.
- The code is untyped (R47).
- The engine never writes TOML, and writes no other file either (P1). A register change is an edit the agent
  proposes and the user approves (R40).

## Consequences
A misspelt key or table name is ignored silently; the schema reference says so and tells agents to copy the names.
A table where a list belongs, or a number where a string belongs, is caught as a Python type error while loading and
reported as a register of the wrong shape; only some such mistakes have a message of their own. Adding a register key
is one check in `prepare` and one line in the schema reference.

## Reconsider if
The engine must write the register or a lock file beside it (D4), misspelt keys cost a real round, or a consumer
needs findings in a machine-readable schema (D8).
