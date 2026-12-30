# Limits of the site build

What one Zensical build of this site can hold, what Zensical offers for a split, and how to test a Zensical upgrade. Each number carries its day and version. A number older than the pin in `pyproject.toml` is a lead: measure it again with `maaling/maal.sh` before you build on it.

## Page count: one build stops at about 63,500 pages

Measured 2026-12-27 with `maaling/smaasider.sh`, which builds pages of a dozen lines each with the site's own `zensical.toml`.

| Pages | 0.1.7 | 0.1.8 |
|---:|---|---|
| 35,000 | builds, 81 s, 1.9 GB | builds, 77 s, 1.9 GB |
| 50,000 | | builds, 164 s, 2.2 GB |
| 57,500 | | builds, 157 s, 3.3 GB |
| 61,250 | | builds, 187 s, 3.5 GB |
| 63,125 | | builds, 200 s, 3.5 GB |
| 63,359 | | builds, 285 s, 2.8 GB |
| 63,593 | | stalls |
| 64,062 | | stalls |
| 65,000 | | stalls |
| 66,000 | | stalls |
| 70,000 | stalls | stalls |

- **Stall**: the build prints `Build started`, then uses no CPU and about 100 MB until it is killed. It prints no message and never exits.
- The page count decides it, the content does not: the stall comes with pages of a dozen lines.
- `MAKS_SIDER` in `generator/generate.py` stops the generator at 55,000 pages. A site with more pages needs more than one build.

## Memory: pages and content both cost

Memory here is the highest sum of resident memory over the build's processes, sampled every 2 seconds by `maaling/maal.sh`. The cgroup's `memory.peak` is no measure: the file cache fills it up to `MemoryHigh`.

Full build on the real data, 2026-12-27, 35,162 pages, 345 MB of Markdown, under the low limits of `build.sh` (`MemoryHigh=5G`):

| | 0.1.7 | 0.1.8 |
|---|---:|---:|
| Zensical step, cold | 338 s | 368 s |
| Zensical step, warm (`.cache` kept, same data) | | 120 s |
| Whole `build.sh`, cold | | 600 s |
| Whole `build.sh`, warm | | 335 s |
| Memory, cold | 4.6 GB | 4.5 GB |
| Memory, warm | | 4.7 GB |

- **Per page**: 44 to 57 KB before any content (the table of small pages). For this site that is about 1.9 GB.
- **Per content**: the other 2.7 GB follows the 345 MB of Markdown, about 8 MB of memory for each MB of Markdown.
- **Estimate for one build with all harvested texts** (not measured): 564 MB of Markdown (next section) and the two lines above give about 6.3 GB. That is above the 6 GB cap of the low limits in `build.sh` and below the 8 GB cap of the high ones. The line rests on one point.

## All harvested texts: the generator is measured, the build is not

Run once on 2026-12-30, Zensical 0.1.8, cold, on a copy with the 20,030 harvested files that are not on `main` and a new text index (27,314 documents), under the low limits of `build.sh`. **`maal.sh` stopped the build by mistake, so it does not show whether one build is enough.**

| | |
|---|---:|
| Pages | 35,163 |
| Markdown | 564 MB |
| Law text in it | 429 MB on 14,515 pages |
| Generator | about 306 s |
| Zensical step until it was stopped | about 118 s |
| Highest memory until then | 4.5 GB |
| Swap in use when it was stopped | 0.4 GB |
| Kills by the memory limit | 0 |

- **4.5 GB is a lower bound**, not the peak of a whole build.
- **The verdict `gået i stå` was wrong.** Zensical wrote files to `.cache` until the second it was stopped. `maal.sh` compares the CPU time of the living processes with the highest sum it has seen. When the generator ends, its CPU time (about 300 s here) leaves the sum, and Zensical has 120 s to pass it. With the shorter generator run of 2026-12-27 it did.
- `maal.sh` is corrected in commit 2698a6e20: its stall clock also restarts when the CPU sum falls. `maaling/maal_tjek.sh` checks that in about 40 s. Do not trust `gået i stå` from an older `maal.sh` on a run of `build.sh` with this much text. `smaasider.sh` starts no generator, so the page count table is not affected.
- 13,528 document pages still say that the text is not fetched. That includes files that hold only metadata. 9 texts are over `MAKS_TEGN` and are not shown.

## Search: one entry per document, no law text

Counted in the build of 2026-12-27: 108,015 entries, 39 MB, 4.6 MB gzipped. The index is the same byte for byte under 0.1.7 and 0.1.8.

- Law text is outside the index: `generator/lovtekst.py` marks its headings `data-search-exclude`. More texts add no entries.
- A bill or decision without a page already has its entry, as a row on a list page (42,578 entries under `forarbejder/`, 34,664 under `praksis/`). A page for it moves the entry, it does not add one.
- The entry threshold of Zensical is in the ADR.

## Links: what checks them

Counted in the generated Markdown of 2026-12-27: about 552,000 links between pages, 240,000 of them to an anchor. 336,000 run between `dok/` and the other folders. Of the 76,000 links from one document page to another, 85% stay inside one collection and 16% inside one year.

- `zensical build --strict` checks a link and its anchor only between Markdown files of the same build.
- `tests/kontrol.py` finds a link to a missing page in the built site. It does not check the anchor of a link.
- A split that takes links out of Zensical's check needs the owner's yes first.

## Several builds for one site: what Zensical offers

Read in Zensical's documentation and roadmap on 2026-12-27.

- **Not available**: the roadmap lists "Multiple projects" (project composition, cross-project links, cross-project navigation, combined and independent deployment) and "Search across sites" as open items without a date. The documentation has no page on it, and no supported plugin does it. Zensical runs no MkDocs plugin outside its own list.
- **Documented, usable for a split we build ourselves**: a config file per build (`-f`) with its own `docs_dir` and `site_dir`; a menu entry that is not a Markdown page becomes a URL; search can be turned off per build or per page; instant navigation reads `sitemap.xml` and keeps the search index while the reader moves.
- **Undocumented**: the format of `search.json` (as built: a `config` object and an `items` list whose `location` is relative to the site root), whether strict mode accepts a relative link to a folder outside the build, and how instant navigation behaves across outputs that were built apart.
- **Untested idea that keeps addresses, menu and search as they are**: build each part as if it were the whole site, with its pages at their final paths, then copy the outputs into one folder and join the `items` lists and the sitemaps. Under one Zensical version the theme files have the same names in every part; 0.1.7 and 0.1.8 name them differently, so all parts need the same version.

## Testing a Zensical upgrade

Run from the repo root, each command inside `nix develop -c`, outside the command sandbox. `maal.sh` and `smaasider.sh` take the build lock themselves.

1. Set the pin in `pyproject.toml` and run `uv lock --project legoleze/web`. Done when `uv.lock` names the new version.
2. Run the fixture tests (the command is in `../AGENTS.md`). Done when every test passes.
3. Build the real data from cold: `legoleze/web/maaling/maal.sh fuld legoleze/web/build.sh`. Done when the log has `No issues found`, the result line says `ok`, and `tests/kontrol.py` prints `OK`.
4. Run the same command again for the warm numbers.
5. Probe the page count: `legoleze/web/maaling/smaasider.sh N` for the highest count that builds and the lowest that stalls in the table above. Done when you know whether the stall moved.
6. Write the new numbers and their day into the tables of this file. Done when no row of "Page count" or "Memory" is older than the pin. If the stall moved, tell the owner before you change `MAKS_SIDER`.

To compare the output of two versions, build the same `docs/` with each and compare the HTML after you take out the theme file names and the `generator` tag. Between 0.1.7 and 0.1.8 no page of 35,163 differed.
