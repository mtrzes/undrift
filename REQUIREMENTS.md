# undrift: requirements

Status: settled 2026-12-08, revised the same day after two independent reviews; nothing built yet. This document
follows the conventions it requires (R6): ids (R, P, N, D, Q) never change, a new entry takes the next free number in
its series, and a dropped requirement stays in place marked "Withdrawn:".

## Problem

Planning documents, specs and decision logs that several people edit by hand drift with every editing round. A
question gets renumbered and its citations now point at the wrong question. A value changes in one section and not in
the four others that repeat it. A working assumption gets called a decision. A source is cited but never listed. A
ticket that carries a copy of the document falls behind it.

Generating the document from a model, a graph or a template does not fix this. People edit and comment on the document
itself, so a generated document either overwrites their edits or forces someone to copy them back, and the model then
drifts from the document one level down.

undrift keeps the document as the source of truth and checks it. It was extracted from a prototype used over several
editing rounds on one multi-team planning document and its ticket copy.

## Principles

- P1. The documents are the source of truth. undrift generates no document and never writes to one.
- P2. A register holds only what the documents cannot say about themselves. It lists no occurrence locations: the
  engine finds every occurrence itself, because a list of where things appear is a second copy that drifts every
  round. The register may name documents by alias and the sections that hold item lists, sources or copies.
- P3. Findings are deterministic and self-proving. A check that cannot show it would have caught a planted drift does
  not count as a check.
- P4. Agents do the inference and the engine does the judging. Model output enters only through the register, where it
  is tested before it is trusted, and a register change that clears a finding needs the user's approval (R40).
- P5. Small and dependency-free. Add a mechanism when real rounds show the drift it prevents.

## Non-goals

- N1. Generating, rewriting or syncing documents. undrift proposes edits; a person approves them and the agent applies
  them with whatever tools reach the source.
- N2. Checking whether a claim is true. undrift checks consistency, not facts about the world.
- N3. Requirements management. It works on ordinary prose, not on a special item syntax.
- N4. Code documentation in a repository. Tools that compare docs with code cover that.

## Users and runs

- R1. The first user is the author, through coding agents. The tool is public from the start, so nothing in it may
  assume one project, language, company or document platform.
- R2. An agent runs undrift once per editing round, in this order: fetch each copy from its destination and check it,
  so an edit made in a copy is seen before anything overwrites it; check the documents before editing; update the
  register in the same round as any deliberate change; check after editing; push the copies; fetch each copy back and
  check it again.
- R3. A copy check reads the copy fetched from its destination, never the payload that was sent: only the fetched copy
  shows what the destination changed.
- R4. Each round keeps, in the project beside the register: the document exports, the fetched copies, the render that
  was pushed, the report, a copy of the register as it stood, the alias bindings and the engine version. A past round
  can then be replayed exactly, and real documents can seed the selftest and evals. These files can hold private text
  and never enter the undrift repository.

## Sources and inputs

- R5. The engine reads Markdown only. Every source (Google Docs, ClickUp, Notion, Confluence, local files) is exported
  to Markdown before a check, preferably with the platform's own Markdown export. The skill tells the agent how to
  export each common source with the tools at hand.
- R6. undrift may require a few conventions in the documents it checks: ids that never change (new items go at the
  end, and an answered item stays in place with a marker), and references that name their target. Bootstrap proposes a
  short convention note for each document, added only on approval.
- R7. Withdrawn: the Google Docs JSON converter is deferred (D3).
- R8. Documents and copies are named by an alias in the register and located at invocation (for example
  `--doc plan=plan.md --copy ticket=ticket.md`), so the register holds no paths or URLs that differ between machines.
  A registered document or copy that is not supplied is a configuration error.

## The register

- R9. One register covers a set of documents. References between documents are checked like references within one.
  An item's identity is its document alias, its item list and its local id. Each item list has one home document, and
  each reference pattern is bound to one item list. A reference that could land on more than one item is an error.
- R10. The register is a TOML file in the user's project folder, with a `schema_version`. It is never stored in the
  undrift repository.
- R11. Agents write the register's patterns, not people. A pattern is a literal phrase where one is enough, matched on
  word boundaries, and a regex only where needed.
- R12. Every pattern carries examples, which the engine tests each time it loads the register; a failing example stops
  the run with a configuration error. A fact pattern needs positive examples with the value each must capture,
  including two that capture different values, so a pattern that ignores the value fails. Every pattern needs at least
  one negative example that must not match. A marker pattern (answered, decided, working, open) needs presence
  examples only.
- R13. All language-specific wording lives in the register: reference phrasings, answered markers, decision and
  working labels, and the phrases that cite an item as still open. Documents in any language work.
- R14. Bootstrap: the agent reads the documents and proposes register entries, grouped by kind (item lists, facts,
  decisions, sources, retired wording, copies). The user confirms each group and can remove single entries. The
  selftest then proves the register fires on the real documents.

## Checks in v1

- R15. Ids. Numbered or headed items (open questions, numbered findings) keep their identity. Each item has a key phrase
  that must stay in it. A renumbered or reworded list, a missing item, an unregistered item, or a status in the document
  that differs from the register (open or answered) is an error. A named section that is missing is one configuration
  error, not one error per item.
- R16. References. Every citation of an item, within a document or across documents, lands on an existing item, or it
  is an error. A citation of an answered item in a sentence that also contains one of the register's open phrases is an
  error. A reference that does not name its target is a warning.
- R17. Withdrawn: suspect references are deferred (D4).
- R18. Repeated facts. Every match of a fact's registered patterns captures a value equal to the fact's canonical
  value, compared after normalizing whitespace and digit grouping, or it is an error. Each fact has a minimum number of
  occurrences per document, counted as distinct matched spans: overlapping matches from different patterns count once,
  and two statements in one paragraph count twice. Copies never count. Fewer occurrences than the minimum is a warning
  that the wording slipped past the patterns. (The prototype counted one hit per pattern match, so two patterns
  matching the same sentence counted it twice and could hide a missing occurrence.)
- R19. Decisions. Each decision has a status (decided or working) and an owner in the register; a decided one also has
  a date. A decided-label date that differs from the register is an error. These are warnings: a decided item mentioned
  in a section the register marks as holding working assumptions without the decided label, a decided item called
  working, and a working item given the decided label.
- R20. Sources. The register names each document's sources section; several documents may share one. A cited or linked
  source that the relevant sources section does not list is a warning. The register can exempt link prefixes, such as
  links into the documents themselves.
- R21. Retired wording. A phrase removed in an earlier round must not come back; its return is an error.
- R22. Withdrawn: historical sections are deferred (D6).
- R23. Copies. Each copy has its own normalization rules in the register (escaping, autolinks, list markers the
  destination rewrites), tested by examples as in R12. Three kinds in v1:
  - whole document: compared line by line with a fresh render of its source, after normalization;
  - one section: compared line by line with that section of its source, named by its section id (R43);
  - sent snapshot: withdrawn, deferred (D5);
  - rewritten summary: not compared line by line. It is registered as an ordinary document whose facts, decisions and
    references are checked. A summary cites items; it never defines them, so an item it leaves out is not missing.
  Only whole-document and section copies can be stale.
- R24. The source wins. A difference makes the copy stale. Lines are compared three ways against the last pushed render
  kept under R4: a line only in the copy and not in that render is reported as "edited in the copy", so it can be
  brought back into the source; a line only in the copy that is in that render is reported as "removed from the source
  since the last push". With no kept render, a line only in the copy is reported as "present only in the copy", with
  no direction.

## The agent's role

- R25. The agent proposes anchored edits in a findings note, in a format the engine defines and `anchors` verifies.
  Each edit names its document alias, and its anchor must match exactly one paragraph of a fresh export. Edits are
  applied only on the user's approval, per item. A finding that calls for a register change goes in as a register
  proposal under R40, not as an edit.
- R26. No free-reading model pass in v1. When a fact runs below its minimum occurrences, the agent looks for the
  reworded occurrence and proposes a new pattern with examples for the register; R12 and the selftest then prove it.
  Anything else the agent notices that a pattern can express also goes in as a proposed register entry, not as a
  finding.
- R27. The README states the limit plainly: a paraphrase that triggers no warning goes uncaught.

## CLI

- R28. Commands: `check`, `render` (the payload for a copy), `refs` (every reference and the item it lands on),
  `anchors` (verify a findings note's anchors), `selftest`, and `guide` (print the skill, or install its stub; R32).
- R29. Human-readable output by default. `--json` prints versioned JSON on stdout with, for each finding: code,
  severity, register id and document alias, plus evidence: the paragraph and its line number, or for a finding about
  something absent, the expected id, the count against the minimum, or the side of the diff. Each match shows its
  matched text and captured value.
- R30. Exit codes: 0 when the check completed with no errors, 1 when it found errors, 2 when the register or the inputs
  are invalid or the run was incomplete.

## Packaging and distribution

- R31. A standalone Python CLI, standard library only, Python 3.11 or later, published on PyPI and run with `uvx`. The
  skill pins the version it was written for (`uvx undrift@<version>`), so findings don't change between rounds because
  a new release came out.
- R32. The round procedure lives once, in the package. `undrift guide` prints it. `undrift guide --install DIR` writes
  a stub `SKILL.md` in the open Agent Skills format into an agent's skills folder (for example `.claude/skills/undrift/`
  or `.agents/skills/undrift/`): frontmatter plus the instruction to run `uvx undrift@<version> guide`. The stub holds
  no procedure, so there is no second copy to drift. An `AGENTS.md` or editor rule holds only a one-line pointer.
- R33. The register schema reference and the export instructions ship in the package beside the procedure and are
  printed by `undrift guide <topic>`. A small runnable example with two documents and one copy lives in `examples/`.
- R34. Licensed under Apache-2.0. Public on GitHub under mtrzes.
- R35. A company plugin marketplace follows public releases and never gates them: a thin Claude Code plugin carrying
  the same stub, pinned to a released version. An upgrade is one reviewed change of the pin.

## Proof before the public release

- R36. Mutation selftest: `undrift selftest` plants one drift per register entry (each item, fact, decision, source,
  retired phrase and copy) into temporary copies of the real exports, and fails unless each plant produces a new
  finding at the planted spot. Entries where no mutation applies are listed separately.
- R37. A fixture suite over a small synthetic document set, one test per check, running in CI on the public repository.
- R38. An agent-level eval on Claude Code and Codex: an agent following the procedure on a seeded document set catches
  the planted drift and proposes correct anchored edits. Scored pass or fail per plant.
- R39. Before release, the engine reproduces the prototype's findings on a kept round whose register is known, except
  for differences recorded with the test (Markdown input instead of the prototype's structured export, and R18's
  counting).

## Added in review

- R40. Register values, statuses and patterns are the last approved expectations. An agent may propose any register
  change, but one that makes a finding disappear is applied only on the user's explicit approval, shown as a
  before and after diff.
- R41. The engine's Markdown model is defined and documented: the blocks it reads (headings, paragraphs, ordered and
  unordered lists, links), list numbering taken from position rather than from the digits an exporter wrote, and
  paragraphs compared after reflowing line breaks, with link destinations kept. Fixtures cover a reflowed paragraph
  that keeps its identity and a changed link destination that is still detected.
- R42. Observations the agent cannot express as a pattern go in a separate "unproven observations" section of the
  findings note. They have no severity, never block a round, and are never mixed with the engine's findings.
- R43. Every section the register names (item lists, sources, copied sections) gets a register id plus its current
  heading text. Everything else in the register refers to the section by id, so renaming a heading is one register
  edit and every copy or list bound to it stays bound.

## Deferred

- D1. An MCP server: worth it only when a client without shell access needs undrift.
- D2. A free-reading paraphrase pass: added when replays of kept rounds show paraphrase drift that slipped past both the
  patterns and the minimum-occurrence warning, at more than about one real case per few rounds, and a trial pass finds
  mostly true candidates on both agents.
- D3. A Google Docs JSON converter: added if a kept round shows the platform's own Markdown export getting numbering or
  structure wrong.
- D4. Suspect references (formerly R17): a stored hash of each item's text flags citations of an item whose text
  changed. Needs a lock file the engine writes (the standard library reads TOML but cannot write it), a hash that
  ignores the answered marker, and a confirmation flow that is not a rubber stamp.
- D5. Sent snapshots: a dated copy sent outside and never updated, whose items must keep meaning what was sent. Needs
  keys frozen at send time, so a deliberate rewording does not fail the snapshot for good.
- D6. Historical sections (formerly R22): sections exempt from facts, decision labels, retired wording and
  open-citation checks, because they legitimately quote old values. Added when a document with a decision log or round
  notes raises false errors.
- D7. Converters for other platforms.

## Prior art

A survey on 2026-12-08 found no tool doing this whole job. The closest:

- [context-drift](https://github.com/conorbronsdon/context-drift) checks repeated facts across files from a manifest.
  Ideas taken: value normalization (R18), whole-word matching (R11) and exit code 2 (R30). Its marker for dated
  records informs D6, and its read-only discovery command informs bootstrap (R14).
- [OpenFastTrace](https://github.com/itsallcode/openfasttrace) and
  [Doorstop](https://github.com/doorstop-dev/doorstop) trace requirements with stable ids, but need their own syntax.
  Their item revisions, which make older citations suspect, inform D4.
- [Duvet](https://github.com/awslabs/duvet) checks that a quoted phrase still exists in its target, which is what the
  key phrase in R15 does.
- [Vale](https://github.com/vale-cli/vale) enforces wording rules but has no notion of items or references.

## Open design questions

- Q1. How Markdown exports differ between platforms (list numbering, nested lists, line breaks in a paragraph), and
  whether the model in R41 survives all of them. The fixtures decide.
- Q2. Resolved: a section copy names its section by a register id (R43).
