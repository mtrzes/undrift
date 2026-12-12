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
- `selftest` plants a drift, in memory, for each item, fact, reference and copy in the register, and reports each
  `caught`, `missed` or `skipped`.

Every document and copy is read from `<alias>.md` in DIR, or beside the register without it; a copy's alias is its id.
Name `--dir` in every run of a round, so that none reads an older export.

| Exit | `check` | `selftest` | What you do |
|---|---|---|---|
| 0 | no errors | no plant missed | Go on. Read each warning. Report each `skipped` entry as unproven. |
| 1 | errors | a plant missed | Put each error in the findings note. A missed entry cannot report drift: fix it. |
| 2 | one message, nothing checked | the same | The register or an input is invalid: fix it and rerun. |
| 2 | a report with `config` findings | the same | The other findings still count. See below. |

A `config` finding (`section-missing`, `section-ambiguous`, `key-ambiguous`) means a registered heading or key phrase
could not be placed in the document. Its fix is a document edit or a change of the register's `heading` or `key`, and
either needs approval. A `missed` entry is usually a pattern that can match only its registered value, a reference
pattern too narrow to match another id, or a copy rule that swallows the difference.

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
   proposal. An `item-moved` whose note says the key phrase "is now in item" another number means the list was
   renumbered: propose restoring the numbers. Renumbering the register instead is a register change (section 4),
   offered only with this warning: every citation of an old number, in the documents and outside them, then names
   another item, and no check reports it. Write the findings note and wait for the user's answer on each item.
3. **Edit, and update the register in the same round as any deliberate change.** Before applying an approved edit,
   export its document again to a scratch file outside the round folder and search it for the anchor as plain text,
   ignoring case. The scratch export serves only this search and is not kept. The anchor must occur exactly once: with
   none or several, stop and propose the edit again. Apply the edits with whatever tool reaches the source, then the
   register additions and the approved register changes.
4. **Check after editing.** Export every document again into the round folder, copy the fetched copies from `before/`
   beside them, and run `check REGISTER --dir <round>`. If the register changed, run `selftest REGISTER --dir <round>`:
   each changed entry must be `caught`. Diff each new export against its export in `before/`: a paragraph changed
   without approval was edited at the source during the round, so report it. Every error except `copy-stale` is now
   gone, or listed in the note as left open by the user. List the copies still `copy-stale` there and ask which to push.
5. **Push the copies.** For each copy the user said to push, run `render REGISTER COPY_ID --dir <round>` and write its
   output to the destination with whatever tool reaches it.
6. **Fetch each copy back and check it again.** Fetch every pushed copy from its destination into the round folder,
   over the old one, and run `check REGISTER --dir <round>`. Check the fetched copy, never the payload you sent: only
   the fetched copy shows what the destination changed. A `copy-stale` that remains may be the destination rewriting
   text: compare the two blocks before proposing a copy rule. After applying a register change approved at this
   step, make the register diff in section 4 of the note again and run `check` and `selftest` again with
   `--dir <round>`: a copy that got a rule must come out `caught`. Last, copy the register into the folder.

## Bootstrap

1. Make the first round folder, with no `before/`. Export the documents and fetch the copies into it; read them all.
   A copy not yet at its destination starts as an empty `<id>.md`, so the engine loads and `render` prints its text.
2. Propose register entries grouped by kind, in this order: item lists (with their sections and reference patterns),
   facts, decisions, retired wording, copies. Show the document text each entry comes from. Where occurrences of a fact
   disagree, show them and ask which value is canonical.
3. The user confirms each group and can remove single entries. Write only what was confirmed.
4. Run `check REGISTER --dir <round>` until the register loads, then `selftest REGISTER --dir <round>` until every
   entry is `caught` or its `skipped` reason is one the user accepts: that proves the register fires on the documents.
5. Propose a short convention note for each document, added only on approval: ids never change, a new item goes at
   the end, an answered item stays in place with its marker, and a reference names its target.
6. Copy the confirmed register into the round folder: the next round diffs its register against this copy.

## The findings note

Your note to the user, kept in the round folder, with these sections in this order. An empty section says "none".

1. **Engine findings.** Every error, warning and `config` finding of the check report, once each, by code and entry.
2. **Proposed edits.** Each names its document alias, quotes the whole paragraph it changes, gives the new paragraph,
   and names an **anchor**: a plain-text substring of that paragraph, without Markdown syntax. The new paragraph
   changes only what the finding needs: any other rewording is a proposal of its own.
3. **Register additions.** Every entry added this round, and every label, marker, reference or fact pattern with its
   examples. After bootstrap these need no separate approval, and every one is listed here.
4. **Register changes, each applied only on approval.** Anything else: a value, status, date, key phrase, heading,
   minimum, a copy rule (`[[copy.rule]]`, new or changed), a narrowed or replaced pattern, a removal. Show each as
   before and after, with the document text that prompted it and the occurrences that disagree. End the section with
   a diff of the register against the previous round's kept copy.
5. **Copies to push.** Filled in at step 4 of the round, and saying "after the check that follows the edits" until
   then. Each copy still `copy-stale` after editing, pushed only on the user's go-ahead.
6. **Unproven observations.** What your own reading noticed and no pattern can express. They carry no severity, never
   block the round, and stay out of section 1.

## `fact-thin`

A `fact-thin` warning means a document holds fewer occurrences of a fact than its minimum: the wording slipped past the
patterns, or the statement is gone. The engine runs no model pass, so the search is yours: find the reworded
occurrence; the warning lists the lines that did match. Add a `[[fact.pattern]]` with examples for it, and let `check`
and `selftest` prove it. A statement removed on purpose calls for a lower minimum, which is a register change. Anything
else you notice splits the same way: a register entry if a pattern can express it, else an unproven observation.

## Hard rules

- Write to a document or a copy only after the user approved that item. The engine writes to nothing.
- Never clear a mismatch by changing an approved register value on your own: it is a register change.
- A clean check proves the registered expectations hold, not that the documents agree: a paraphrase that matches no
  pattern and trips no minimum goes uncaught. Say so when you report a clean round.

## References

- [references/register-schema.md](references/register-schema.md): read before writing or changing a register entry,
  and when a run exits 2 with a message you cannot place.
- [references/markdown-model.md](references/markdown-model.md): read before writing a pattern or a section heading,
  and when a finding's line, item number or section is not the one you expected.
- [references/exporting.md](references/exporting.md): read before exporting a source or fetching a copy.
