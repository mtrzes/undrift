# undrift: requirements

Status: settled 2026-12-08, revised after two independent reviews, trimmed, split and signed off on 2026-12-10, then
amended with the design decisions now recorded in docs/adr/ and five review fixes (dates, list numbering, reference
selftest, diff alignment, duplicate ids), on 2026-12-12 with the scope record and the lookup before an edit (R50 to
R53), and on 2026-12-13 with two review fixes (R28, R51). The engine is built at version 0.1.0;
plugins/undrift/HOW-IT-WORKS.md describes what it does. Ids (R, P, N, D, Q) never change, a new entry takes the next
free number in its series, and a dropped entry stays in place marked "Withdrawn:". Entries are grouped by part, so ids
are not in order.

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

- P1. The documents are the source of truth. The engine generates no document and never writes to one.
- P2. A register holds only what the documents cannot say about themselves. It lists no occurrence locations: the engine
  finds every occurrence itself, because a list of where things appear is a second copy that drifts every round. The
  register may name documents by alias and the sections that hold item lists or copies.
- P3. Findings are deterministic and self-proving. A check that cannot show it would have caught a planted drift does
  not count as a check.
- P4. Agents do the inference and the engine does the judging. A pattern an agent writes is tested before it is trusted
  (R12, R36), and a change to an approved register value needs the user's approval (R40).
- P5. Small and dependency-free. Add a mechanism when real rounds show the drift it prevents.
- P6. The engine exists to bring drift that mechanical checks can catch to the agent's attention, because a model's own
  reading misses some of it. It need not be elaborate or complete: the agent's inference covers the rest. A simple check
  that works beats an elaborate one that breaks.

## Non-goals

- N1. Generating or rewriting documents. The agent proposes edits, a person approves them, and the agent applies them
  with whatever tools reach the source. The engine never pushes a copy; the agent does (R2), using `render`.
- N2. Checking whether a claim is true. undrift checks consistency, not facts about the world.
- N3. Requirements management. It works on ordinary prose, not on a special item syntax.
- N4. Code documentation in a repository. Tools that compare docs with code cover that.

## Users

- R1. The first user is the author, through coding agents. The tool is public from the start, so nothing in it may
  assume one project, language, company or document platform.

## Part A: the engine

What the code enforces. Each requirement here is code with tests, and grows the engine.

### Inputs

- R5. The engine reads Markdown only. Every source (Google Docs, ClickUp, Notion, Confluence, local files) is exported
  to Markdown before a check, preferably with the platform's own Markdown export. v1 claims only the platforms whose
  real exports passed the parser gate (R49), starting with those easiest to reach; the rest are listed as untested.
- R7. Withdrawn: the Google Docs JSON converter is deferred (D3).
- R8. Documents and copies are named by an alias in the register, and alias `plan` is read from `plan.md` in the
  register's folder, from the path its source entry names (R50), or, whatever its source, from `plan.md` in the folder
  `--dir` names. A run is `undrift check register.toml`, where `undrift` means the plugin's engine script run through
  uv (R31). A registered document or copy whose file is missing is a configuration error.
- R50. The register records the scope: where each guarded document lives, and what was left out on purpose. A
  `[[source]]` entry names the alias of a document or a copy and either a `path`, a local Markdown file that the engine
  reads in place, relative to the register's folder, or an `at`, any other location, which the engine never reads and
  the agent exports from (R5). An `[[excluded]]` entry names a location and the reason it is out of scope; the engine
  checks its shape and reads nothing from it. `--dir` reads every alias from that folder, so a kept round replays (R4).
- R41. The engine's Markdown model is defined and documented: the blocks it reads (headings, paragraphs, ordered and
  unordered lists, links, and pipe tables parsed as rows of cells, each row one block), list numbering as CommonMark
  gives it (a list starts at its first item's number and counts by position after that, whatever digits an exporter
  wrote on later items), and paragraphs compared after reflowing line breaks, with link destinations kept. Any other
  block, such as a code block, is kept as a plain-text block that is still matched and compared. Fixtures cover a
  reflowed paragraph that keeps its identity, a changed link destination that is still detected, a drifted value in a
  table, a list written as `1. 1. 1.` that counts 1, 2, 3, and a list resumed after a paragraph that keeps counting.

### The register

- R9. One register covers a set of documents. References between documents are checked like references within one. An
  item's identity is its document alias, its item list and its local id. Each item list has one home document, and each
  reference pattern is bound to one item list. A reference that could land on more than one item is an error.
- R10. The register is a TOML file in the user's project folder, with a `schema_version`. A user's register is never
  stored in the undrift repository.
- R11. Agents write the register's patterns, not people. A pattern is a literal phrase where one is enough, matched on
  word boundaries, and a regex only where needed. A literal phrase marks the part it captures with one of three
  placeholders: `{id}`, `{value}`, or `{date}`. `{date}` always matches ISO dates; it matches numeric dates only when
  the register sets their order (day first or month first), and day, month word and year only when the register lists
  the month words. A date it captures is converted to ISO before it is compared, so a register date is written in ISO.
  Anything else is a regex with one capture group, and its capture is compared as written. Phrases and key phrases
  match regardless of case, and any run of whitespace matches any other; a regex matches exactly as written.
- R12. Every pattern carries examples, which the engine tests each time it loads the register; a failing example stops
  the run with a configuration error. A fact pattern needs a positive example with the value it must capture. A regex
  pattern also needs at least one negative example that must not match. A status marker needs presence examples, and one
  that captures a value (such as a decided date) also needs a positive example with the value it must capture.
- R13. All language-specific wording lives in the register: reference phrasings and status markers. Documents in any
  language work.
- R43. Every section the register names (item lists and copied sections) gets a register id plus its current heading
  text. Everything else in the register refers to the section by id, so renaming a heading is one register edit and
  every copy or list bound to it stays bound.

### Checks

- R15. Ids. Numbered, headed or key-phrase-only items (open questions, numbered findings, bullets in an assumptions
  list) keep their identity. An item's local id is its position in an ordered list, the label the list's id pattern
  captures for labelled items (such as "F3."), or its register id for key-phrase-only items. Each item has a key phrase
  that must stay in it; a key phrase that matches two items is a configuration error found while checking, and the order
  of key-phrase-only items is not checked. An item list may register a status marker (such as answered), optionally
  capturing a value such as a date. A renumbered or reworded list, a missing item, an unregistered item, two items with
  the same local id, a marker whose presence differs from the register's status, or a captured value that differs from
  the register's, is an error. A
  named section that is missing is one configuration error, not one error per item.
- R16. References. Every citation of an item, within a document or across documents, lands on an existing item, or it is
  an error. A citation of a key-phrase-only item lands when the reference pattern's capture contains exactly one item's
  key phrase. A citation that lands on the wrong existing item is caught only through the renumbering or rewording that
  moved it (R15), not at the citation (D4). Citing an answered item as open (D9) and references that don't name their
  target (D10) are deferred.
- R17. Withdrawn: suspect references are deferred (D4).
- R18. Repeated facts. Every match of a fact's registered patterns captures a value equal to the fact's canonical value,
  compared after removing whitespace (so space-grouped digits compare equal; commas and dots are left alone, since their
  meaning depends on language) and, for a `{date}` capture, after conversion to ISO (R11), and for a `{value}` capture
  after trimming brackets, quotes and punctuation from the edges of both sides, or it is an error. A fact names the
  documents it must appear in, each with a minimum number of occurrences; other documents have none. Occurrences are
  counted as distinct matched spans: overlapping matches from different patterns count once, and two statements in one
  paragraph count twice. Copies never count. Fewer occurrences than the minimum is a warning that the wording slipped
  past the patterns. (The prototype counted one hit per pattern match, so two patterns matching the same sentence
  counted it twice and could hide a missing occurrence.)
- R19. Decisions are an item list (R15) of key-phrase-only items, whose status marker is decided and captures a date;
  working means the marker is absent. They add no check of their own. Where a decision's date repeats elsewhere, it is
  registered as a fact (R18). Checking labels where a decision is mentioned outside its home list is deferred (D15).
- R20. Withdrawn: sources are deferred (D11).
- R21. Retired wording. A phrase removed in an earlier round must not come back. It is registered as a fact (R18) with
  no capture and no occurrences allowed, and its return is an error with its own finding code. Until historical sections
  exist (D6), a legitimate historical mention is handled by narrowing the pattern, under R40.
- R22. Withdrawn: historical sections are deferred (D6).
- R23. Copies. Each copy has its own normalization rules in the register, for what the destination rewrites (escaping,
  autolinks). A rule is an ordered regex substitution, a pattern and a replacement applied in order to both sides,
  tested by examples as in R12, and nothing more. `render` prints the source text a copy should hold, the whole document
  or one section with its heading line, unnormalized. A check compares that text with the fetched copy block by block
  (R41), after normalization. Two kinds are compared in v1:
  - whole document;
  - one section, named by its section id (R43).
  Sent snapshots are deferred (D5). A rewritten summary is not a copy: it is registered as an ordinary document whose
  facts, decisions and references are checked. A summary cites items; it never defines them, so an item it leaves out
  is not missing.
- R24. The source wins. A difference makes the copy stale, and each differing block is reported as "only in the copy" or
  "only in the source", so the agent can judge whether a copy-only block is an edit worth bringing back. Telling an edit
  in the copy from a removal in the source is deferred (D12).

### CLI

- R28. Commands: `check`, `render` (the payload for a copy), `selftest` and `where` (R51). `check --no-copies` checks
  the documents only and reads no copy file, for an edit outside a round (R53); its summary line says so.
  `selftest --no-copies` plants in the documents only.
- R51. `where REGISTER TARGET` prints, before an edit, what the register ties to a target, found by the code `check`
  uses. For a fact, named by its id: every occurrence in every document. For an item, named as a finding names it
  (`questions.3`): the item and every citation that lands on it. For a place, `alias:line`: the same for each fact
  stated in the block at that line and for each item the block belongs to or cites. Each place is printed as
  `alias:line` with the matched text and the copies that hold it. It reads the documents and no copy. A place that no
  entry reads is not an error; a target that names no fact, item or place is a configuration error, and so is a
  registered section that does not resolve, since its items could not be listed. It lists only what is registered,
  which is the limit R27 states.
- R29. Output is human-readable. The output of `check`, `selftest` and `where` opens with the engine version; `render`
  prints only the copy's text. Each finding shows its code, severity, register id
  and document alias, plus evidence: the paragraph and its line number, or for a finding about something absent, the
  expected id, the count against the minimum, or the side of the diff. Each finding shows the matches that caused it,
  with matched text and captured value, and a warning about too few occurrences lists the ones found. Machine-readable
  output is deferred (D8).
- R30. Exit codes: 0 when the check completed with no errors, 1 when it found errors, 2 when the register or the inputs
  are invalid or the run was incomplete. A configuration error found while loading the register stops the run. One found
  while checking, such as a missing named section, is reported with the other findings, and the exit code is 2.
  `selftest` exits 0 when no plant was missed, 1 when any was missed, and 2 on a configuration error. `render` and
  `where` exit 0, or 2 on a configuration error or an unknown copy or target.

## Part B: the procedure

What the skill asks of the agent. Each requirement here is SKILL.md text and adds no engine code beyond the commands
Part A already names. The round is proved by the seeded-round eval (R38). The lookup before an edit (R53) is measured,
with no pass threshold, by the large before-edit eval. The scope step (R52) has no eval yet.

- R2. An agent runs undrift once per editing round, in this order: fetch each copy from its destination and check it, so
  an edit made in a copy is seen before anything overwrites it; check the documents before editing; update the register
  in the same round as any deliberate change; check after editing; push the copies; fetch each copy back and check it
  again.
- R3. A copy check reads the copy fetched from its destination, never the payload that was sent: only the fetched copy
  shows what the destination changed.
- R4. The engine's output is the check report. The agent's note to the user, holding findings, proposed edits, register
  proposals and unproven observations, is the findings note. Each round keeps, in a folder of its own in the project:
  the document exports, the fetched copies, the check reports, the findings note, and a copy of the register as it
  stood. The folder then replays as it is (R8), and real documents can seed the selftest and evals. These files can hold
  private text and never enter the undrift repository.
- R6. undrift may require a few conventions in the documents it checks: ids that never change (new items go at the end,
  and an answered item stays in place with a marker), and references that name their target. Bootstrap proposes a short
  convention note for each document, added only on approval. For a renumbered list the agent proposes restoring the
  registered numbers. Renumbering the register instead is a change under R40, offered only with a warning about the
  citations it breaks.
- R52. Scope comes first and stays the user's decision. Before bootstrap, and when asked what is guarded, the agent
  lists what the source holds, with whatever tool reaches it (a file listing in a repository, a folder listing on a
  drive), as a table of one fixed shape: folders with their counts, then files, each with its format, last change and
  state: in, out with its reason, or undecided. The agent may note what it sees, such as a build configuration or a
  deprecation notice, and decides nothing. The user says what is in and what is out, and the agent records both in the
  register (R50). A file with no decision shows as undecided in every later listing.
- R14. Bootstrap: the agent reads the documents and proposes register entries, grouped by kind (item lists, facts,
  decisions, retired wording, copies). The user confirms each group and can remove single entries. The selftest then
  proves the register fires on the real documents.
- R25. The agent proposes anchored edits in the findings note, each naming its document alias, quoting the whole
  paragraph it changes, and naming an anchor: a plain-text substring of that paragraph, without Markdown syntax. An
  edit changes only what its finding needs: any other rewording is a proposal of its own. Before applying, the agent
  confirms by plain text search, ignoring case, that the anchor occurs exactly once in a fresh export. After applying,
  it diffs the new export against the previous one and confirms only the approved paragraphs changed. Edits are applied
  on the user's approval, per item. A finding that calls for a register change goes in as a register proposal under
  R40, not as an edit. An engine command that verifies anchors is deferred (D14).
- R53. Before it changes text in a guarded document, in a round or outside one, the agent runs `where` (R51) on each
  paragraph it will change, then reads the documents for what depends on that text and is not registered, which goes the
  way of R26. The change is then one set: every place found, and the register change that states the new expectation
  (R40). After editing, the agent runs `check`; outside a round it keeps no round folder, checks without the copies
  (R28) and reports each copy that holds a changed place as stale. A document written anew is drafted beside the other
  documents' exports and replaces the document only when `check` on the draft, without the copies, is clean.
- R26. The engine runs no model pass. When a fact runs below its minimum occurrences, the agent looks for the reworded
  occurrence and proposes a new pattern with examples for the register; R12 and the selftest then prove it. Anything
  else the agent notices that a pattern can express goes in as a proposed register entry, and the rest of its own
  reading goes in the unproven-observations section (R42).
- R40. Register entries are the last approved expectations. After bootstrap, adding an entry, or a pattern with its
  examples, needs no separate approval, but every addition is listed in the findings note. Any other change after
  bootstrap (a value, status, date, key phrase, minimum, normalization rule, a narrowed or replaced pattern, or a
  removal) is shown as before and after, with the document text that prompted it and the occurrences that disagree, and
  applied only on the user's approval. The findings note includes a diff of the register against the previous round's
  kept copy (R4).
- R42. Observations the agent cannot express as a pattern go in a separate "unproven observations" section of the
  findings note. They have no severity, never block a round, and are never mixed with the engine's findings.

## Part C: packaging and distribution

- R31. undrift ships as one plugin: a Claude Code manifest and a Codex manifest over the same skill and the same engine.
  The engine is one standard-library Python entry script for Python 3.11 or later, run through uv, with pure sibling
  modules it imports; only the entry script reads files, prints or exits. The plugin's version pins the engine, so
  findings don't change between rounds unless the plugin is updated.
- R32. The round procedure lives once, in the plugin's `SKILL.md`, which Claude Code and Codex install natively. An
  agent without plugin support reads the same file from a checkout; an `AGENTS.md` or editor rule holds only a one-line
  pointer to it.
- R33. The register schema reference and the instructions for exporting common sources to Markdown (R5) sit beside
  `SKILL.md` as references. A small runnable example with two documents and one copy lives in `examples/`.
- R34. Licensed under Apache-2.0. Public on GitHub under mtrzes.
- R27. The README states the limit plainly: a paraphrase that triggers no warning goes uncaught.
- R35. Withdrawn.

## Part D: building

- R44. Each commit names the requirement ids it builds and reports its net production and test lines. One requirement
  taking more than about 100 net production lines is flagged to the owner, with the count and what the lines buy, and
  the owner decides.
- R45. The engine, selftest included, has a soft cap of about 700 production lines. It steers agents away from bloat and
  never blocks what the architecture needs to do its work. Crossing it is a warning: the agent says why the lines are
  needed or proposes a simpler design, and the owner decides whether to go over.
- R46. A new function, parameter or constant needs a non-test caller; a parameter only a test passes is refused.
- R47. Development uses pytest and ruff (check and format) as dev-only tools. The shipped engine stays standard library
  only (R31). The code is untyped, and there are no pre-commit hooks: the agent runs ruff and pytest before each commit.
- R48. CI runs on pull requests and pushes to `main`: ruff check, ruff format check and pytest, which runs `selftest`
  and a clean `check` on `examples/` (R33), on Linux with Python 3.11 and the newest Python. The engine touches only
  files, so no other platform is tested until a user reports a platform-only break.
- R49. The first build step is the R41 parser, run on real exports (kept privately under R4) from Google Docs' Markdown
  export and hand-written Markdown first; other platforms follow as exports become easy to reach. Synthetic documents
  written for the purpose and exported from those platforms are committed as public fixtures. No check is built until
  the block model holds on them.

## Proof before the public release

- R36. Mutation selftest (engine): `undrift selftest` plants drift for each register entry into an in-memory copy of the
  parsed real exports (nothing is written to disk), with one simplest mutation per kind (item, fact, reference, copy),
  planted once per list item, once per fact pattern that has an occurrence (a retired pattern from its own example),
  once per reference, and in every block of a copy that is not already stale. It fails unless each plant produces a new
  error naming that entry's register id, over whatever findings already exist; a fact or copy is caught only when all
  its plants are. A reference plant makes its first citation point at an item that does not exist. Entries where no
  mutation applies, such as a reference pattern that matches no citation, are listed as skipped with the reason. It
  proves each entry is live and not swallowed by normalization; it does not prove a pattern is broad enough, which is
  the limit R27 states.
- R37. A fixture suite over a small synthetic document set, one test per check, running in CI on the public repository.
- R38. An agent-level eval on a seeded round: Claude Code and Codex each follow the procedure once, and one agent runs
  the same round once without the engine as a baseline. Each run is scored by hand against a checklist of the planted
  drift and the edits it should propose, against a pass threshold written down before the runs. An automated harness is
  deferred (D13).
- R39. Withdrawn: replay parity with the prototype is dropped. The selftest on real documents (R36) and the fixtures
  (R37) prove the checks.

## Proposed: assumptions and what rests on them

Status: proposed on 2026-12-13, not signed off; nothing here is built. It answers the gap the large before-edit eval
names: a sentence that is true only while something else holds, and does not state it ("one week after training
ends"), is read by no pattern, so neither `where` nor `check` sees it.

An **assumption** is a registered entry that other text rests on: an item (a working assumption, an open question, a
decision) or a fact. A **dependent** is a sentence that is true, or makes sense, only while an assumption holds as
registered, whether or not it cites it. Telling assumptions and dependents apart is judgement about language, so a
model makes it (P4) and the register keeps the result as exact tokens; the engine judges only that structure.

The engine then builds a graph from the register. Its nodes are items, facts and dependents; its edges are the new
`rests_on` edges, and only those. Citations stay what they are: the engine finds them in the documents (P2, R16), and
`where` already lists them for each item it names (R51). A change to one node reaches every node that rests on it,
directly or through others, and the engine can list that reach before an edit without reading any meaning.

- R54. A `[[dependent]]` entry names a document alias, a key phrase that must stay in one block of that document (as
  for a key-phrase-only item, R15), the entries it rests on (`rests_on`: items as `list.id`, facts by id, other
  dependents by id), and for each edge the state it was last confirmed against (`confirmed`: for an item with a status,
  its status and any captured value; for an item without one, such as a working assumption, its registered key phrase;
  for a fact, its value; none for an edge to a dependent). A list item may carry `rests_on` and `confirmed` too, so a
  decision can rest on a working assumption. An edge to no entry, an edge to an item or a fact without `confirmed`, or
  a cycle, is a configuration error.
- R55. Checks. A dependent whose key phrase is in no block is an error (`dependent-missing`); in two blocks, a
  configuration error, as for items. A dependent whose assumption's registered state differs from its `confirmed`
  state is an error (`dependent-unconfirmed`) naming the assumption and both states; so is every node that rests on an
  unconfirmed one, naming the path. An item with a status that rests on an item without one, such as a decision
  resting on a working assumption, is a warning (`rests-on-open`).
- R56. `where` on an assumption also lists every node that rests on it, directly or through others, each with its
  place and the path that reaches it; on a place, it lists what each dependent in that block rests on. The walk
  follows `rests_on` edges only. `selftest` plants one drift per dependent, its key phrase removed, which must raise a
  new finding; a plant changes blocks only (ADR 0005), so `dependent-unconfirmed`, which compares two register values,
  is proven by a register test instead.
- R57. Classification is the agent's reading. At bootstrap and in step 2 of "Before an edit" (R53), the agent reads
  for assumptions and dependents and proposes `[[dependent]]` entries, listed as additions under R40. It reads with a
  model, never with a pattern over prose. A sentence that rests on something no entry holds gets that assumption
  proposed first, as an item or a fact; what cannot be registered goes in the unproven observations (R42).
- R58. Re-confirmation. When an assumption's registered state changes under R40, the agent shows each node that rests
  on it, with its paragraph, the path and the state before and after, and proposes for each one: an anchored edit
  (R25), a new `confirmed` state when the sentence still holds, or dropping the edge. A new `confirmed` state is a
  register change approved per dependent, never as a batch.
- R59. Proof before building (P5, ADR 0008). Two proofs, both needed. First, a kept real round shows the drift: an
  assumption changed and a dependent that did not state it was left stale. Second, a seeded eval in the style of the
  large before-edit eval, with a pass threshold written before the runs. In it, each task changes an assumption, and
  some of the dependents to update do not state it, some of them two edges away; the engine scores the edits under an
  answer key. The eval measures two things: the agent's classification against a hand key (dependents found, and
  false ones), and how many tasks end with every dependent updated, with dependents registered against the current
  skill. R54 to R56 are built only if a kept round shows the drift and the second measure beats the current skill by
  the threshold; R57 and R58 can be tried as skill text first.

Out of scope here: whether a dependent still follows from an assumption's new state (the model's reading under R58),
relations other than "rests on", such as two assumptions that contradict each other (unproven observations), and an
assumption whose text changes while its registered state does not (D4). Estimated cost, flagged under R44: about 80 to
110 net production lines, for the register validation and cycle check, two finding codes and a warning, the walk in
`where` and `check`, and one plant. Flagged under R45 too: the engine is at 778 production lines (ADR 0008), already
over the soft cap of about 700, so building this takes it to about 860 to 890.

## Deferred

- D1. An MCP server: worth it only when a client without shell access needs undrift.
- D2. A free-reading paraphrase pass: added when replays of kept rounds show paraphrase drift that slipped past both the
  patterns and the minimum-occurrence warning, at more than about one real case per few rounds, and a trial pass finds
  mostly true candidates on Claude Code and Codex.
- D3. A Google Docs JSON converter: added if a kept round shows the platform's own Markdown export getting numbering or
  structure wrong.
- D4. Suspect references (formerly R17): a stored hash of each item's text flags citations of an item whose text
  changed. Needs a lock file the engine writes (the standard library reads TOML but cannot write it), a hash that
  ignores the answered marker, and a confirmation flow that is not a rubber stamp.
- D5. Sent snapshots: a dated copy sent outside and never updated, whose items must keep meaning what was sent. Needs
  keys frozen at send time, so a deliberate rewording does not fail the snapshot for good.
- D6. Historical sections (formerly R22): sections exempt from facts and retired wording (and from decision labels and
  open citations, once D15 and D9 exist), because they legitimately quote old values. Added when a document with a
  decision log or round notes raises false errors.
- D7. Converters for other platforms.
- D8. Machine-readable output (formerly part of R29): added when a consumer such as CI or the eval needs more than exit
  codes and finding codes.
- D9. Answered items cited as open (formerly part of R16): needs a defined scope for "cited as open" that works across
  languages. Added when the agent's own reading keeps missing such citations.
- D10. References that don't name their target (formerly part of R16): needs a pattern kind for bare references.
- D11. Sources (formerly R20): every cited or linked source appears in a sources section. Comes back for links first,
  which are exact tokens.
- D12. Telling an edit in a copy from a removal in its source (formerly part of R24): a three-way comparison against the
  last pushed render. Added when a copy-only line is misjudged in a real round.
- D13. An automated eval harness on Claude Code and Codex (formerly part of R38): added when the procedure text
  regresses in a way a hand-scored run missed. The large before-edit eval (R53) already starts Claude Code runs headless
  and scores them by the engine; Codex and the seeded round have none.
- D14. An engine command that verifies a findings note's anchors (formerly in R25): added when an edit lands on the
  wrong paragraph despite the search before and the diff after.
- D15. Checking decision labels at mentions outside a decision's home list (formerly part of R19): added when the
  agent's own search for a decision's key phrase misses a contradicting label in a real round.
- D16. A PyPI release (formerly R31's distribution): `uvx undrift` for CI, plain use and agents without plugins.
  Prepared separately; it never blocks a plugin release.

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
  whether the model in R41 survives all of them. The parser gate (R49) decides on real exports, and the fixtures keep
  the answer.
- Q2. Resolved: a section copy names its section by a register id (R43).
