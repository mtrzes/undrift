---
name: undrift
description: Keep hand-edited planning documents, specs and decision logs, and the copies of them held elsewhere such as a ticket, consistent across an editing round, catching renumbered items, broken citations, a value changed in one place only, retired wording that came back and stale copies. Use to run a round before and after such documents are edited, or to bootstrap the register for a new document set.
---

# undrift

The documents are the source of truth. A **register** (`register.toml`, in the user's project) holds what they cannot
say about themselves: which items exist, which facts repeat and with what value, which wording is retired, which copies
live elsewhere. The **engine** reads Markdown exports and reports every place where the documents disagree with the
register. It is deterministic: you do the reading, the proposing and, on approval, the editing.

## The engine

The engine is `../../scripts/undrift.py`, relative to this skill's folder. Run it through uv:

```sh
uv run --no-project --no-config --script ../../scripts/undrift.py check REGISTER [--dir DIR]
uv run --no-project --no-config --script ../../scripts/undrift.py render REGISTER COPY_ID [--dir DIR]
uv run --no-project --no-config --script ../../scripts/undrift.py selftest REGISTER [--dir DIR]
```

- `check` prints the **check report**: each finding with its code, severity, register entry, document and line, and
  the text that caused it.
- `render` prints the text a copy should hold and nothing else: the payload to push.
- `selftest` plants one drift per register entry, in memory, and reports each entry `caught`, `missed` or `skipped`.

Every document and copy is read from `<alias>.md` in the register's folder, or in DIR. A copy's alias is its id.

| Exit | `check` | `selftest` | What you do |
|---|---|---|---|
| 0 | no errors | every plant caught | Go on. Read each warning. Report each `skipped` entry as unproven. |
| 1 | errors | a plant missed | Put each error in the findings note. A missed entry cannot report drift: fix it. |
| 2 | invalid register or input, or a `config` finding | the same | The run proves nothing: fix the cause, rerun. |

A `missed` entry is usually a pattern that can match only its registered value, a reference pattern too narrow to
match another id, or a copy rule that swallows the difference.

## The round

Run one round per editing round, with the steps in this order. With no register yet, bootstrap first.

Keep the round in a folder of its own in the user's project, such as `rounds/2026-12-10/`, and never in the undrift
repository or plugin: these files can hold private text. `before/` holds the exports and fetched copies the round
opened with. The top level holds the exports after editing, the copies fetched back, every check report, the findings
note and, at the close, a copy of the register as `register.toml`, so `check <round>/register.toml` replays the round.

1. **Fetch each copy from its destination and check it.** Export every document and fetch every copy into `before/`,
   then run `check REGISTER --dir <round>/before`. Read the `copy-stale` findings first: a block reported "only in the
   copy" may be an edit someone made there. Propose bringing it into the source, because step 5 overwrites it.
2. **Check the documents before editing.** The same report covers them. For each error, decide whether the document
   drifted or the change was deliberate: drift becomes a proposed edit, a deliberate change becomes a register
   proposal. Write the findings note and wait for the user's answer on each item.
3. **Edit, and update the register in the same round as any deliberate change.** Apply the approved edits with
   whatever tool reaches the source, then the register additions and the approved register changes. After any register
   change run `selftest`: the changed entry must be `caught`.
4. **Check after editing.** Export every document again into the round folder, copy the fetched copies from `before/`
   beside them, and run `check REGISTER --dir <round>`. Every error except `copy-stale` is now gone, or listed in the
   findings note as left open by the user. The `copy-stale` findings name the copies to push.
5. **Push the copies.** For each stale copy the user wants updated, run `render` and write its output to the
   destination with whatever tool reaches it.
6. **Fetch each copy back and check it again.** Fetch every pushed copy from its destination into the round folder,
   over the old one, and run `check` again. Check the fetched copy, never the payload you sent: only the fetched copy
   shows what the destination changed. A `copy-stale` that remains is the destination rewriting text (escaping,
   autolinks): propose a `[[copy.rule]]` for it as a register change. Then copy the register into the round folder.

## Bootstrap

1. Export the documents, fetch the copies, and read them all.
2. Propose register entries grouped by kind, in this order: item lists (with their sections and reference patterns),
   facts, decisions, retired wording, copies. Show the document text each entry comes from. Where occurrences of a fact
   disagree, show them and ask which value is canonical.
3. The user confirms each group and can remove single entries. Write only what was confirmed.
4. Run `check` until the register loads, then `selftest` until every entry is `caught` or its `skipped` reason is one
   the user accepts. The selftest is the proof that the register fires on the real documents.
5. Propose a short convention note for each document, added only on approval: ids never change, a new item goes at
   the end, an answered item stays in place with its marker, and a reference names its target.

## The findings note

Your note to the user, kept in the round folder, with these sections in this order. An empty section says "none".

1. **Engine findings.** Every error and warning of the check report, once each, with its code and register entry.
2. **Proposed edits.** Each names its document alias, quotes the whole paragraph it changes, gives the new paragraph,
   and names an **anchor**: a plain-text substring of that paragraph, without Markdown syntax. Before applying one,
   search a fresh export for the anchor as plain text, ignoring case: it occurs exactly once. After applying, diff the
   new export against the previous one: only the approved paragraphs changed.
3. **Register additions.** Every entry, and every pattern with its examples, added this round. Additions need no
   separate approval after bootstrap, and every one is listed here.
4. **Register changes.** Anything else: a value, status, date, key phrase, heading, minimum, normalization rule, a
   narrowed or replaced pattern, a removal. Show each as before and after, with the document text that prompted it and
   the occurrences that disagree. End the section with a diff of the register against the previous round's kept copy.
5. **Unproven observations.** What your own reading noticed and no pattern can express. They carry no severity, never
   block the round, and stay out of section 1.

## `fact-thin`

A `fact-thin` warning means a document holds fewer occurrences of a fact than its minimum: the wording slipped past the
patterns, or the statement is gone. The engine runs no model pass, so the search is yours: find the reworded occurrence
in that document; the warning lists the lines that did match. When you find it, add a `[[fact.pattern]]` with examples,
then let `check` and `selftest` prove it. When the statement was removed on purpose, lowering the minimum is a register
change. The same split holds for anything else you notice: what a pattern can express becomes a proposed register
entry, and the rest is an unproven observation.

## Hard rules

- Write to a document or a copy only after the user approved that item. The engine writes to nothing.
- A finding that calls for a register change is a register proposal, not a document edit.
- Never clear a mismatch by changing an approved register value on your own: show the change as a before and after and
  wait for approval.
- A clean check proves the registered expectations hold, not that the documents agree: a paraphrase that matches no
  pattern and trips no minimum goes uncaught. Say so when you report a clean round.

## References

- [references/register-schema.md](references/register-schema.md): read before writing or changing a register entry,
  and when a run exits 2 with a message you cannot place.
- [references/markdown-model.md](references/markdown-model.md): read before writing a pattern or a section heading,
  and when a finding's line, item number or section is not the one you expected.
- [references/exporting.md](references/exporting.md): read before exporting a source or fetching a copy.
