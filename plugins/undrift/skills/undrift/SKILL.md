---
name: undrift
description: Keep hand-edited planning documents, specs and decision logs, and the copies of them held elsewhere such as a ticket, consistent across an editing round, catching renumbered items, broken citations, a value changed in one place only, retired wording that came back and stale copies. Use to run a round before and after such documents are edited, to decide which documents are in scope and bootstrap their register, or before any single edit to a guarded document, to see every other place that depends on the text about to change.
---

# undrift

The documents are the source of truth. A **register** (`register.toml`, in the user's project) holds what they cannot
say about themselves: which items exist, which facts repeat and with what value, which wording is retired, which copies
live elsewhere. The **engine** reads Markdown exports and reports every place where the documents disagree with the
register. It is deterministic: you do the reading, the proposing and, on approval, the editing.

## The engine

The engine is `../../scripts/undrift.py`, relative to this skill's folder. Run it through uv:

```sh
uv run --no-project --no-config --script ../../scripts/undrift.py check REGISTER [--dir DIR] [--no-copies]
uv run --no-project --no-config --script ../../scripts/undrift.py render REGISTER COPY_ID [--dir DIR]
uv run --no-project --no-config --script ../../scripts/undrift.py selftest REGISTER [--dir DIR] [--no-copies]
uv run --no-project --no-config --script ../../scripts/undrift.py where REGISTER TARGET [--dir DIR]
```

- `check` prints the **check report**: each finding with its code, severity, register entry, document and line, and
  the text that caused it.
- `render` prints the text a copy should hold and nothing else: the payload to push.
- `selftest` plants a drift, in memory, for each item, fact, reference and copy in the register, and reports each
  `caught`, `missed` or `skipped`.
- `where` prints what the register ties to a fact (`go-live`), an item (`questions.3`) or one paragraph
  (`ALIAS:LINE`): every place that states the fact, the item and every citation that lands on it, and the copies
  that hold each place. It reads no copy. Run it before an edit: see "Before an edit".
- `--no-copies`, on `check` and on `selftest`, reads the documents only and no copy file: for an edit outside a round.

Every document and copy is read from `<alias>.md` in DIR. Without `--dir`, a document or copy whose `[[source]]` entry
has a `path` is read where it lives, and anything else from `<alias>.md` beside the register; a copy's alias is its id.
Name `--dir` in every run of a round, so that none reads an older export.

| Exit | `check` | `selftest` | What you do |
|---|---|---|---|
| 0 | no errors | no plant missed | Go on. Read each warning. Report each `skipped` entry as unproven. |
| 1 | errors | a plant missed | Put each error in the findings note. A missed entry cannot report drift: fix it. |
| 2 | one message, nothing checked | the same | The register or an input is invalid: fix it and rerun. |
| 2 | a report with `config` findings | its plants, marked incomplete | The other findings still count. See below. |

A `config` finding (`section-missing`, `section-ambiguous`, `key-ambiguous`) means a registered heading or key phrase
could not be placed in the document. Its fix is a document edit or a change of the register's `heading` or `key`, and
either needs approval. A `missed` entry is usually a pattern that can match only its registered value, a reference
pattern too narrow to match another id, or a copy rule that swallows the difference.

## The round

Run one round per editing round, with the steps in this order. With no register yet, settle the scope and
bootstrap first.

Keep the round in a folder of its own in the user's project, such as `rounds/2026-12-10/`, and never in the undrift
repository or plugin: these files can hold private text. `before/` holds the exports and fetched copies the round
opened with. The top level holds the exports after editing, the copies fetched back, every check report, the findings
note and, at the close, a copy of the register as `register.toml`, so `check <round>/register.toml` replays the round.

1. **Fetch each copy from its destination and check it.** Export every document and fetch every copy into `before/`,
   then run `check REGISTER --dir <round>/before`. Read the `copy-stale` findings first: a block reported "only in the
   copy" may be an edit someone made there. Propose bringing it into the source, because step 5 overwrites it.
2. **Check the documents before editing.** The same report covers them. For each error, decide whether the document
   drifted or the change was deliberate: drift becomes a proposed edit, a deliberate change becomes a register proposal.
   Before you propose an edit, look up its paragraph as "Before an edit" says. An `item-moved` whose note says the key
   phrase "is now in item" another number means the list was renumbered: propose restoring the numbers. Renumbering the
   register instead is a register change (section 4), offered only with this warning: every citation of an old number,
   in the documents and outside them, then names another item, and no check reports it. Write the findings note and wait
   for the user's answer on each item.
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

## Before an edit

One edit made in one place is how drift starts: the same value, date or name stands elsewhere, and something cites
the item you are about to move. So before you change text in a guarded document, in a round or as a single edit
outside one:

1. **Look up what the register ties to the text.** For each paragraph you will change, run `where REGISTER ALIAS:LINE`,
   with the document's alias and a line of the paragraph. It prints each fact stated there with every place that
   states it, in every document, and each list item the paragraph belongs to or cites, with every citation that lands
   on that item. When you know the entry, name it instead: `where REGISTER go-live`, `where REGISTER questions.3`.
   `0 entries` means the register ties nothing to the paragraph. When `where` stops on a section that does not
   resolve, repair the heading or the register first. In a round, name the round's `--dir`. Outside one, a document
   whose source has a `path` is read where it lives; if any document has none, export them all afresh into a scratch
   folder and name it with `--dir`.
2. **Read for what the register does not know.** `where` lists registered dependencies only, however long its list
   is. Search every document for the same value, date, name or number said in other words, and for sentences that are
   true only while the old text stands. Search for the thing itself, not for one spelling of the words around it: when
   a number moves, search for each affected number on its own. A paragraph is wrapped, so a label can end one line and
   its number or value start the next: search for the label alone as well. Read every hit, and never cut a search's
   output short. Each one you find is part of the edit. If a pattern can express it, add it to the register, as one
   more pattern of the fact or as a new entry, so the next lookup lists it: a register addition. If none can and it
   is a sentence that rests on an assumption, propose it as a `[[dependent]]`, with the assumption first if no entry
   holds it (see "Assumptions and dependents"); otherwise report it as an unproven observation. When the edit changes
   an assumption, its dependents are part of the edit too.
3. **Make it one change.** The change is every place from steps 1 and 2, plus the register entry that states the new
   expectation: a fact's new `value`; an item's new key phrase, status or number; for a renamed term, the old wording
   as a retired fact, so it cannot come back. Deleting or inserting an item in a numbered list moves every later
   number: run `where` on each later item, rewrite each citation it lists to the item's new number, and renumber the
   register's items to match. Propose the whole change at once: a change of an approved register value needs the
   user's approval, like the edit itself.
4. **Edit, then check.** Apply the document edits and the register change together, then run `check`, and `selftest`
   when the register changed. Where step 1 read exports, export the documents again after the edit and name that
   folder: the first export holds the text from before it. The check must end with no error and with no warning that
   was not there before, `copy-stale` aside: a copy that holds a place you changed is stale until a round pushes it.

A single edit outside a round keeps no round folder, writes no findings note and pushes no copy. Its check is
`check REGISTER --no-copies` and its selftest `selftest REGISTER --no-copies`, unless the copies were fetched just
now. Report each copy that `where` named on a place you changed (`in copy ticket`): it is stale until the next round
pushes it.

To write a whole document anew, first read every register entry that names its alias. Write the draft as `<alias>.md`
in a scratch folder beside copies of the other documents, run `check REGISTER --no-copies --dir` on that folder, and
let the draft replace the document only when that check is clean.

## Assumptions and dependents

An **assumption** is a registered entry that other text rests on: an item (a working assumption, an open question, a
decision) or a fact. A **dependent** is a sentence that is true, or makes sense, only while an assumption holds as
registered, whether or not it cites it: "Training ends the Friday before the switch" rests on the go-live date and
states no date. No search finds it, so the register keeps each one as a `[[dependent]]` table. The engine does not
read these tables: they are yours to read and keep.

```toml
[[dependent]]
doc = "plan"                                    # the alias of the document that holds the sentence
quote = "Training ends the Friday before"       # an exact substring of the sentence, found nowhere else
rests_on = ["go-live"]                          # what it rests on: items as list.id, facts by id
```

- **Find them by reading.** At bootstrap, and in step 2 of "Before an edit", read the documents for assumptions and
  dependents yourself, never with a pattern over prose, and propose each dependent as a register addition. A sentence
  that rests on another dependent is registered against the assumption underneath. A sentence that rests on
  something no entry holds gets that assumption proposed first, as an item or a fact; what cannot be registered goes
  in the unproven observations.
- **Register only what would mislead.** Propose a dependent only if a plausible change of its assumption would leave
  a reader who trusts the sentence with a wrong figure, a wrong action or a false belief, and that would matter to a
  decision. "The trip costs 900 in all" counts: the fare in it can change. "The low fare was a pleasant surprise"
  does not: it goes stale when the fare rises, but nobody decides anything by it. Keep such a sentence out of the
  register and out of the unproven observations. This limits what you register, never what you edit: when an edit
  makes any sentence false, its correction is part of that edit.
- **Carry them through an edit.** When an edit changes an assumption, read every `[[dependent]]` whose `rests_on`
  names it. For each one, propose an anchored edit of its sentence, say why it still holds, or propose dropping it.
  The edit's register change updates the table's `quote` to the new sentence, or removes the table with the sentence.

## Scope

What undrift guards is the user's decision. Settle it before bootstrap, and again when the user asks what is
guarded or a listing shows a file with no decision.

1. **List what the source holds**, with whatever tool reaches it: a file listing in a repository, a folder listing
   on a drive. Show one table, the folders first with their file counts, then the files of each folder the user
   wants opened:

   | Location | Files | Format | Last change | State | Notes |
   |---|---|---|---|---|---|

   The state is `in`, `out` with its reason, or `undecided`. It comes from the register's `[[source]]` and
   `[[excluded]]` entries; with no register, everything is undecided.
2. **Note what you see, and decide nothing.** A build configuration beside the files, a deprecation notice, a format
   the engine cannot read (anything but Markdown: see [references/exporting.md](references/exporting.md)) go in the
   notes column. Do not propose what is in or out.
3. **Record the user's answer in the register.** Each document that is in gets a `[[source]]` entry with its alias and
   its `path`, a local Markdown file the engine reads in place, or its `at`, any other location, which you export
   from. Each thing left out gets an `[[excluded]]` entry with `at` and `why`; a whole folder is one entry.
4. A file that is neither in nor excluded stays `undecided` and shows as such in every later listing. Bootstrap
   covers only what is in.

## Bootstrap

1. Make the first round folder, with no `before/`. Export the documents and fetch the copies into it; read them all.
   A copy not yet at its destination starts as an empty `<id>.md`, so the engine loads and `render` prints its text.
2. Propose register entries grouped by kind, in this order: item lists (with their sections and reference patterns),
   facts, decisions, retired wording, copies, dependents (see "Assumptions and dependents"). Show the document text
   each entry comes from. Where occurrences of a fact disagree, show them and ask which value is canonical.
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
- The scope is the user's: add a `[[source]]` or an `[[excluded]]` entry, or remove one, only on the user's word.
- A clean check proves the registered expectations hold, not that the documents agree: a paraphrase that matches no
  pattern and trips no minimum goes uncaught. Say so when you report a clean round.

## References

- [references/register-schema.md](references/register-schema.md): read before writing or changing a register entry,
  and when a run exits 2 with a message you cannot place.
- [references/markdown-model.md](references/markdown-model.md): read before writing a pattern or a section heading,
  and when a finding's line, item number or section is not the one you expected.
- [references/exporting.md](references/exporting.md): read before exporting a source or fetching a copy.
