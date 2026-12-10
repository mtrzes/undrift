# Exporting a source to Markdown

The engine reads Markdown only (R5). Export each source before a check, preferably with the platform's own Markdown
export. Every route below is **untested** for now: the real-export gate (R49) has not run, and only hand-written
Markdown is tested. Where a route is uncertain, it says so.

A copy is always fetched from its destination, never taken from the payload sent (R3): only the fetched copy shows
what the destination changed. Keep each export and each fetched copy in the round's own folder.

After any export, open the result and check the same things:

- a numbered list starts at the number the document shows (later digits don't matter: the parser counts by
  position), and it has not turned into bullets;
- nested lists keep their depth and indent;
- line breaks inside a paragraph are not lost or doubled;
- every table row starts with a pipe (`|`), which the parser needs, and cells hold no stray line breaks.

## Google Docs

**Untested.** In the editor: File > Download > Markdown (.md). Through Drive: export the file with mime type
`text/markdown`. Not every Drive connector exposes that export; if yours does not, use the editor route.
Check numbering and nested lists first; Docs lists are the likeliest to be flattened.

## ClickUp

**Untested.** ClickUp docs and task descriptions can be copied or exported as Markdown in the app; the exact menu path
and an API route that returns Markdown are not yet written down here. Check that checklists and nested lists survive.

## Notion

**Untested.** In the page menu: Export, format Markdown & CSV (a zip with one `.md` file per page). How it numbers lists
and exports databases is unchecked. Check tables (they export as pipe tables) and that nested bullets keep their depth.

## Confluence

**Untested.** There is no known built-in Markdown export. Candidates are a marketplace app, or converting the page's
storage or HTML export with a converter. Treat any converter as unproven: check headings, tables and list numbering
against the page before relying on a check.

## Local files

Already Markdown: read the file as it is. The only export step is the copy fetched back from a destination (R3).
