# An example round

`register.toml` registers two documents and one copy: `plan.md`, the source; `summary.md`, a rewritten summary checked
as a document of its own; and `ticket.md`, the plan's "Open questions" section as fetched back from a ticket system
that escaped an underscore. The set is consistent as committed. From the repository root:

```sh
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py check examples/round/register.toml
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py selftest examples/round/register.toml
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py render examples/round/register.toml ticket
```

Then change `30` in `summary.md`, or swap two questions in `plan.md`, and run `check` again.
