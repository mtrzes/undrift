# Helpdesk migration: project notes

Forty documents describe the move to Relay Desk. People and agents edit them, and undrift keeps them consistent.

| What | Alias | Where |
|---|---|---|
| The plan, the source of truth | `plan` | `docs/plan.md` |
| A team's brief | `<team>-brief` | `docs/<team>-brief.md` |
| A team's cut-over runbook | `<team>-runbook` | `docs/<team>-runbook.md` |
| A team's FAQ | `<team>-faq` | `docs/<team>-faq.md` |

The thirteen teams: billing, technical, onboarding, enterprise, partners, selfservice, security, data, training, comms, finance, legal, quality.

The documents are local Markdown, read and edited in place. No copy of them is held anywhere else.

`register.toml` is the undrift register, as approved in the last round. Every document is `docs/<alias>.md`, so
undrift runs with `--dir docs`.
