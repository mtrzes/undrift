# Exporting a source to Markdown

The engine reads Markdown only (R5). Export each source before a check, preferably with the platform's own Markdown
export. The real-export gate (R49) has run on Google Docs' Markdown export through Drive, the one claimed route;
every other route below is **untested**. Where a route is uncertain, it says so.

A copy is always fetched from its destination, never taken from the payload sent (R3): only the fetched copy shows
what the destination changed. Keep each export and each fetched copy in the round's own folder.

After any export, open the result and check the same things:

- a numbered list starts at the number the document shows (later digits don't matter: the parser counts by
  position), and it has not turned into bullets;
- nested lists keep their depth and indent;
- line breaks inside a paragraph are not lost or doubled;
- every table row starts with a pipe (`|`), which the parser needs, and cells hold no stray line breaks.

## Google Docs

Through Drive: export the file with mime type `text/markdown`. This route was run on 2026-12-11 on one real document
and on two synthetic ones, which are test fixtures. Not every Drive connector exposes that export; if yours does not,
use the editor route, which is **untested**: File > Download > Markdown (.md).

What that export did in those documents (nested lists were in the synthetic ones only):

- Every heading is wrapped in bold (`## **Title**`). A section's `heading` is matched without the bold.
- A top-level list item is a quoted line, `> 1. text` or `> * text`. A nested item is a line with no quote marker,
  indented to its parent's text. The parser reads through the quote: numbering past 10, a list that
  starts at 5, three levels of nesting and numbers nested under bullets came out right.
- An indented paragraph directly after a list came out as part of the list's last item.
- A paragraph with no space after it came out joined to the next one by a hard break, so the two are one block.
  Paragraphs with space after them, or with an empty line between them, came out apart. Where each paragraph is
  registered as an item of its own, check that a blank line separates them in the export.
- Characters that would read as markup are escaped, such as `\_`, and a `\>` or a `1\.` that starts a line. The parser
  reads them as the plain characters.
- A `<pre>` block and inline code that came into the document from HTML came out as plain escaped text, with no fence
  and no backticks. A code block typed in Docs was not tried.
- A copy is compared with its markup, so a copy kept without the headings' bold or without the escapes shows
  `copy-stale` there until a copy rule removes them.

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
