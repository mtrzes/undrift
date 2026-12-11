# Exporting a source to Markdown

The engine reads Markdown only (R5). Export each source before a check, preferably with the platform's own Markdown
export. The real-export gate (R49) has run on one Google Docs document; every other route below is **untested**.
Where a route is uncertain, it says so.

A copy is always fetched from its destination, never taken from the payload sent (R3): only the fetched copy shows
what the destination changed. Keep each export and each fetched copy in the round's own folder.

After any export, open the result and check the same things:

- a numbered list starts at the number the document shows (later digits don't matter: the parser counts by
  position), and it has not turned into bullets;
- nested lists keep their depth and indent;
- line breaks inside a paragraph are not lost or doubled;
- every table row starts with a pipe (`|`), which the parser needs, and cells hold no stray line breaks.

## Google Docs

Through Drive: export the file with mime type `text/markdown`. This route was run on one real document on 2026-12-11.
Not every Drive connector exposes that export; if yours does not, use the editor route, which is **untested**:
File > Download > Markdown (.md).

Docs can export a list inside a quoted run, each line `> 1. text` or `> * text` and ending in a hard break. The parser
reads through the quote, so each line is an item. A plain top-level list and a nested list from Docs are still
unchecked: check numbering and nested lists first.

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
