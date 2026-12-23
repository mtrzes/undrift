# Scope and bootstrap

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
   the engine cannot read (anything but Markdown: see [exporting.md](exporting.md)) go in the notes column. Do not
   propose what is in or out.
3. **Record the user's answer in the register.** Each document that is in gets a `[[source]]` entry with its alias and
   its `path`, a local Markdown file the engine reads in place, or its `at`, any other location, which you export
   from. Each thing left out gets an `[[excluded]]` entry with `at` and `why`; a whole folder is one entry.
4. A file that is neither in nor excluded stays `undecided` and shows as such in every later listing. Bootstrap
   covers only what is in.

## Bootstrap

1. Make the first round folder, with no `before/`. Export the documents and fetch the copies into it; read them all.
   A copy not yet at its destination starts as an empty `<id>.md`, so the engine loads and `render` prints its text.
2. Propose register entries grouped by kind, in this order: item lists (with their sections and reference patterns),
   facts, decisions, retired wording, copies, dependents (see "Assumptions and dependents" in SKILL.md, and
   "Dependents" in [register-schema.md](register-schema.md)). Show the document text each entry comes from. Where
   occurrences of a fact disagree, show them and ask which value is canonical.
3. The user confirms each group and can remove single entries. Write only what was confirmed.
4. Run `check REGISTER --dir <round>` until the register loads, then `selftest REGISTER --dir <round>` until every
   entry is `caught`, or the user accepts why it is `skipped` or `missed`: that proves the register fires on the
   documents.
5. Propose a short convention note for each document, added only on approval: ids never change, a new item goes at
   the end, an answered item stays in place with its marker, and a reference names its target.
6. Copy the confirmed register into the round folder: the next round diffs its register against this copy.

