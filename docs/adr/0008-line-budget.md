# ADR-0008: The engine has a line budget; a mechanism is added when a kept round shows the drift it prevents

- Status: Accepted
- Enforced by: review; standing duty: each commit body names the requirement ids it builds and its net production
  and test lines

## Context
The engine exists to bring drift that mechanical checks can catch to the agent's attention. It need not be complete:
the agent's own reading covers the rest, and a simple check that works beats an elaborate one that breaks (P5, P6).
Review rounds tend to add code, and each added pattern over free text opens new cases to review. reweigh's ADR 0007
set a budget per approved item for the same reason.

## Decision
- Each commit names the requirement ids it builds, and reports its net production and test lines. A requirement that
  takes more than about 100 net production lines stops for the owner, with the count and what the lines buy (R44).
- The engine, selftest included, has a soft cap of about 700 production lines. Crossing it is a warning, not a
  block: the agent says why the lines are needed or proposes a simpler design, and the owner decides (R45).
- A production line is a line of the five scripts in `plugins/undrift/scripts/` that is neither blank nor a comment.
  Tests are reported, not capped.
- A new function, parameter or constant needs a non-test caller; a parameter only a test passes is refused (R46).
- A mechanism is added when real rounds show the drift it prevents. Each deferred mechanism (D1 to D16 in
  [REQUIREMENTS.md](../../REQUIREMENTS.md)) names the evidence that brings it back.
- Deterministic code reads exact tokens and structure. A judgement about language goes to the agent or the owner,
  never to one more pattern in the engine.
- A limit that is not worth its lines is stated under "Known limits" in
  [HOW-IT-WORKS.md](../../plugins/undrift/HOW-IT-WORKS.md), not closed in code.

## Consequences
At version 0.1.0 the engine was 700 production lines. The scope record (R50) and the lookup before an edit (R51) took
it to 777, over the soft cap, with the owner's approval. The parser (R41) and the id check (R15) each passed the
100-line flag with the owner's approval. Some drift stays with the agent's reading, and the known limits stay open
until a round shows one of them costing more than its fix.

## Reconsider if
A kept round shows drift the engine missed that a small mechanism would have caught (add it, with its requirement),
the cap keeps something the design needs out of the engine, or the engine gains maintainers who review by other
means.
