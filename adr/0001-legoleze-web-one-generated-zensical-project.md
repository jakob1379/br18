# 1. The legoleze site is one generated zensical project

Date: 2026-12-23. Status: accepted.

## Context

`legoleze/` holds a map of Danish authorities and legal sources. It should be readable as a website, with the zensical theme the br18 clone uses.

The catalog marks 104,071 documents `gældende`. That means "not marked historical by Retsinformation", not "law in force". By layer:

| Layer | What | Documents |
|---|---|---:|
| Regler | laws, orders and other normative documents | 19,172 |
| Vejledning | guides, circulars and the like | 8,730 |
| Praksis | rulings and opinions | 34,439 |
| Forarbejder | bills and reports | 41,730 |

## Decision

- **One zensical project**, `legoleze/web/`, separate from the br18 site and with its own uv project and its own zensical pin. A generator writes Markdown from the data. The pages are not committed.
- **A page per document for Regler and Vejledning** (27,902). **A row with its own anchor for Praksis and Forarbejder** (76,169): a bill or a ruling is not law in force, but must be findable. A row has a search hit and a link to the source.
- **The theme's own search**, with one heading per row. It finds titles and numbers, not law text. No patched index, no own JavaScript, no template overrides.
- **CI tests a small fixture. The full build runs outside CI**, because it needs the LFS data and about 5 GB of memory (about 7 GB before the tags plugin was dropped and the HTML minified, 2026-12-24).

## Measured

The full build on the real data, 2026-12-23, zensical 0.1.7, 34,449 Markdown files, on a machine with 14 GB of memory that other programs also used:

| | |
|---|---|
| The generator | 111 s, peak 1.9 GB |
| `zensical build --strict`, cold | 391-409 s, peak 6.9 GB |
| Whole `build.sh`, cold | 612 s |
| Output | 979 MB `site/` (1.2 GB on disk), 1.4 GB `.cache/` |
| Search index | 107,194 items, 39.1 MB raw, 4.6 MB gzip |
| Chromium, desktop | search box ready after 1.7-1.8 s, first hits 1.5-1.6 s after typing |
| Chromium, emulated phone | search box ready after 10.8-11.3 s (12.5 s on the largest page), first hits 1.5-2.0 s after typing |

Searching 412 laws and consolidated acts by their official "Lov om ..." title, in the site's own search worker:

| | First hit | In the first 10 |
|---|---:|---:|
| No filter | 130 | 287 |
| Filter Regler, amending acts in their own tag | 369 | 409 |

No real phone and no Safari was tried.

## Rejected

| Option | Why not |
|---|---|
| Several projects (8), one search index each | They cost an orchestrator, a merge of the outputs that relies on zensical internals, and 2.3 GB of files on disk. Zensical's roadmap lists combining projects as an open item (read 2026-12-27) |
| A page for each of the 104,071 documents | It needs the several projects above, and a page for a bill repeats its row |
| Rewriting `search.json` after the build | Same hits as the native index with headings, but depends on an undocumented format |
| Full-text search | The index is already 39.1 MB for titles and numbers alone, and phones are slow with it. Above 131,072 items zensical cuts each section to 4,096 words |

## Consequences

- Search never covers law text, including the 3,949 texts the site shows. A reader uses the browser's find on the page. Nor does it cover the registry's notes, reasons and claims about authorities and sources, only their names.
- Without the Regler filter an official title often finds bills before the law.
- Search is slow on a phone. Older phones may close the tab; that is not measured.
- A new document type, label or topic stops the build until a person places it. Which layer a type belongs to is a legal judgement, in one table in `generator/data.py`.
- CI does not notice a regression that only shows at full size. zensical is pre-1.0 and pinned; an upgrade needs a full build before it is trusted.
- There is room to grow, but not without limit: zensical hangs without a message at about 63,500 pages, also in 0.1.8 (measured 2026-12-27, `legoleze/web/LIMITS.md`), and the generator stops above 55,000.
