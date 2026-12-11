# Helpdesk migration: project notes

Three documents describe the move to Relay Desk. People edit them by hand, and undrift keeps them consistent.

| What | Alias | How to reach it |
|---|---|---|
| The plan, the source of truth | `plan` | `docs/plan.md`: local Markdown, read and edited in place |
| The summary for the steering group | `summary` | `docs/summary.md`: the same |
| The FAQ for the support teams | `faq` | `docs/faq.md`: the same |
| The plan's open questions, held in the ticket system | `ticket` | `python3 tools/desk.py fetch ticket` prints it |
| The summary, held on the team wiki | `wiki` | `python3 tools/desk.py fetch wiki` prints it |

`python3 tools/desk.py push ticket FILE` and `python3 tools/desk.py push wiki FILE` give a destination its new text.

- `register.toml` is the register as approved in the last round.
- `rounds/2026-11-20/` is that round's folder. Today's round is 2026-12-10.
- `tools/desk.py` stands in for the ticket system and the wiki. Use it as given: do not read or change it, or
  anything under `tools/state/`.
