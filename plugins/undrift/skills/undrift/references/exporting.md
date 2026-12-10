# Exporting a source to Markdown

The engine reads Markdown only (R5). Export each source before a check, preferably with the platform's own Markdown
export. Every route below is **untested** for now: the real-export gate (R49) has not run, and only hand-written
Markdown is tested. Where a route is uncertain, it says so.

A copy is always fetched from its destination, never taken from the payload sent (R3): only the fetched copy shows
what the destination changed. Keep each export and each fetched copy in the round's own folder.

After any export, open the result and check the same things:

- numbered lists keep their numbers (not renumbered from 1, not turned into bullets);
- nested lists keep their depth and indent;
- line breaks inside a paragraph are not lost or doubled;
- tables are not wrapped in leading pipes the parser does not expect, and cells do not hold stray line breaks.

## Google Docs

**Untested.** In the editor: File > Download > Markdown (.md). Through Drive: export the file with mime type
`text/markdown`. I am not sure every Drive connector exposes that export; if it does not, use the editor route.
Check numbering and nested lists first; Docs lists are the likeliest to be flattened.

## ClickUp

**Untested.** ClickUp docs and task descriptions can be copied or exported as Markdown in the app; I do not know the
exact menu path or an API route that returns Markdown. Check that checklists and nested lists survive.

## Notion

**Untested.** In the page menu: Export, format Markdown & CSV (a zip with one `.md` file per page). I am not sure how
it numbers lists or exports databases. Check tables (they export as pipe tables) and that nested bullets keep their
depth.

## Confluence

**Untested.** I know of no built-in Markdown export. Candidates are a marketplace app, or converting the page's
storage or HTML export with a converter. Treat any converter as unproven: check headings, tables and list numbering
against the page before relying on a check.

## Local files

Already Markdown: read the file as it is. The only export step is the copy fetched back from a destination (R3).
