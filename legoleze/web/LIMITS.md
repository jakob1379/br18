# Limits of the site build

What one Zensical build of this site can hold, what Zensical offers for a split, and how to test a Zensical upgrade. Each number carries its day and version. A number older than the pin in `pyproject.toml` is a lead: measure it again with `maaling/maal.sh` before you build on it.

## Page count: one build stops at 63,364 files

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
- The number of files in `docs/` decides it, the content does not: 63,363 build and 63,364 stall, and every file counts, not only pages (2026-12-30). The site has 35,165.
- **Cause**: Zensical puts the whole first scan into a channel that holds 64 events of at most 1,024 files, and the thread that fills the channel is the one that should empty it. Two events mark the start and the end, so 62 x 1,024 = 63,488 files fit. The theme's 124 files and `zensical.toml` count too.
- **A patch removes it**: `maaling/zensical-0.1.8-stall.patch`, 24 added lines against Zensical's tag v0.1.8. With it 70,000 small pages build with `--strict` in 417 s and 2.8 GB (one run). The site does not use it: a patched Zensical is a private Rust build for each version.
- `MAKS_SIDER` in `generator/generate.py` stops the generator at 55,000 pages. A site with more pages needs the patch or more than one build.

## Memory: pages and content both cost

`maaling/maal.sh` gives the highest sum of resident memory over the build's processes, sampled every 2 seconds. It leaves out swap, so it is too low when the build swaps. The figures below that say memory plus swap come from a separate sampler (every second, not in the repository), so do not compare them with a result line from `maal.sh`. The cgroup's `memory.peak` is no measure: the file cache fills it up to `MemoryHigh`.

The build as it is now, on the data on `main`, 2026-12-31, 35,163 pages, 277 MB of Markdown, of it 143 MB in snippets, Zensical 0.1.8, cold, one run under the low limits that `build.sh` chose itself: 659 s (generator 289 s, Zensical step 364 s), highest memory plus swap 4,049 MiB (4.0 GiB), 0.8 GiB of swap, the limit never reached. `maal.sh` gave 3,447 MB for the same run: compare an upgrade with that number.

The two versions compared, 2026-12-27, 35,162 pages, 345 MB of Markdown, under the low limits of `build.sh` (`MemoryHigh=5G`). This is from before the law text moved into snippets, and without swap:

| | 0.1.7 | 0.1.8 |
|---|---:|---:|
| Zensical step, cold | 338 s | 368 s |
| Zensical step, warm (`.cache` kept, same data) | | 120 s |
| Whole `build.sh`, cold | | 600 s |
| Whole `build.sh`, warm | | 335 s |
| Memory, cold | 4.6 GB | 4.5 GB |
| Memory, warm | | 4.7 GB |

- **Per page**: 44 to 57 KB before any content (the table of small pages). For this site that is about 1.9 GB.
- **Per content**: about 9.6 MB of memory for each MB of Markdown on a page, and about 4.1 MB for each MB in a snippet. Zensical holds the Markdown of a page in memory six times, to the end of the build (fitted to 14 sample builds of up to 100 MB, 2026-12-30).
- **Malloc settings** in `build.sh` (`MALLOC_ARENA_MAX`, `MALLOC_MMAP_THRESHOLD_`, `MALLOC_TRIM_THRESHOLD_`): they lower the peak by 12 to 13% on pages with much law text in snippets, and by 3 to 6% without snippets (samples).

## All harvested texts: one build holds them, with the law text as snippets

The generator writes the law text of each document page to `tekst/` in the output folder, and the page fetches it with `--8<--`. The finished site is the same: 0 of 35,178 files differ from the build without snippets.

Whole `build.sh` on 35,163 pages with 564 MB of Markdown, Zensical 0.1.8, 2026-12-31. Memory is resident memory plus swap; for the cold run with snippets under 5G/6G/1G `maal.sh` gave 3,979 MB. Each figure is one run unless a range is given; other programs used the machine at the same time.

| Limits (High / Max / Swap) | | Law text on the page | Law text as snippets |
|---|---|---:|---:|
| 7G / 8G / 2G | cold | 1,039 and 1,088 s, 7.4 to 7.6 GiB | 980 s, 4.6 GiB |
| 7G / 8G / 2G | warm, same data | 570 s, 7.1 GiB | 735 s, 4.7 GiB (first version) |
| 7G / 8G / 2G | the next day's data, cold | 926 s, 7.6 GiB | not run |
| 7G / 8G / 2G | the next day's data, on the first day's `.cache` | not run | 993 s, 4.8 GiB |
| 5G / 6G / 1G | cold | **no page after 2,149 s**, stopped by hand | 1,092 s, 4.6 GiB |
| 5G / 6G / 1G | warm, same data | not run | 819 s, 4.7 GiB (first version) |

- "First version" is an earlier form of the snippets with a weaker link check. It passed cold under 5G/6G/1G too (952 s, 4.7 GiB).
- **The margin under the low limits is thin.** In the cold run the swap allowance filled (1 GiB) and the kernel slowed the build 1,023 times (`high` in `memory.events`), with no kill.
- **The generator takes about 190 s more** (490 to 511 s against 306 to 374 s): it reads every page with Zensical's own link reader. In return the Zensical step is shorter.
- **A warm build saves nothing on a new day**: the status date changes most pages. Pages with a snippet also skip Zensical's Markdown cache.
- `build.sh` changes to the output folder before the Zensical step, because Zensical reads `base_path` of the snippets from the working folder and not from the place of `zensical.toml`.
- 13,528 document pages still say that the text is not fetched. That includes files that hold only metadata. 9 texts are over `MAKS_TEGN` and are not shown.

Without snippets one build completes under the high limits, but not under the low ones:

- **It stands still at the low limits, nothing kills it.** On 2026-12-31 it held about 6,005 MiB of memory and swap, and in 7.5 minutes Zensical got 0.00 s of CPU time for its own work and about 520 s went to the kernel. A run on 2026-12-30 was in the same state after two hours (6,153 MB, no HTML page) when the time limit of the agent's shell stopped it.
- `maal.sh` does not see this state: the kernel's CPU time counts as progress. The signs are full swap, a rising `high` count in the scope's `memory.events`, and no new file.
- **Another run on 2026-12-30 was stopped by a fault in `maal.sh`**, not by a limit: when the generator ended, its CPU time left the sum, and the script read that as a stall. Commit 2698a6e20 corrects it, and `maaling/maal_tjek.sh` checks it in about 40 s. Do not trust `gået i stå` from an older `maal.sh` on a run of `build.sh`.

Open:

- The first real daily harvest. The next day's data above was made from another branch's data with edits.
- How much more law text fits under the low limits. An estimate says about 70 MB; not tested.
- `tests/kontrol.py` gave 6 errors on that next day's data, with and without snippets: the issuer name of 6 documents holds the two characters `\n` (for example `P.M.V.\nE.B.` in `retsinfo-2005-9694`), and the page shows them. No issuer name in the catalog on `main` has them (counted 2026-12-31), so the errors come with the harvested data.

## Search: one entry per document, no law text

Counted in the build of 2026-12-27: 108,015 entries, 39 MB, 4.6 MB gzipped. The index is the same byte for byte under 0.1.7 and 0.1.8.

- Law text is outside the index: `generator/lovtekst.py` marks its headings `data-search-exclude`. More texts add no entries.
- A bill or decision without a page already has its entry, as a row on a list page (42,578 entries under `forarbejder/`, 34,664 under `praksis/`). A page for it moves the entry, it does not add one.
- The entry threshold of Zensical is in the ADR.

## Links: what checks them

Counted in the generated Markdown of 2026-12-27: about 552,000 links between pages, 240,000 of them to an anchor. 336,000 run between `dok/` and the other folders. Of the 76,000 links from one document page to another, 85% stay inside one collection and 16% inside one year.

- `zensical build --strict` checks a link and its anchor only between Markdown files of the same build. It does not check a link inside a snippet.
- The generator therefore puts each internal link of the law text on the page as an unused link definition (`[lt-1]: address`), and `--strict` checks those. If the definitions do not give exactly the same addresses as the text, or an address has a space (Python-Markdown would show the definition as text), the law text stays on the page. Today no page needs that.
- With planted faults, `--strict` reports the same 73 faults with and without snippets. Two things differ: the same bad address twice on a page is reported once, and the warning points to the end of the page.
- **The links are found with `zensical.collectors.references`, an internal module of Zensical.** It can change in any version, so the tests must pass at each upgrade; `test_strict_melder_links_i_lovteksten_uanset_formen` covers it.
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
2. Run the fixture tests (the command is in `../AGENTS.md`). Done when every test passes. An import error or a fault in `linkmaal` means that Zensical changed its internal link reader.
3. Build the real data from cold: `legoleze/web/maaling/maal.sh fuld legoleze/web/build.sh`. Done when the log has `No issues found`, the result line says `ok`, and `tests/kontrol.py` prints `OK`.
4. Run the same command again for the warm numbers.
5. Probe the page count: `legoleze/web/maaling/smaasider.sh N` for the highest count that builds and the lowest that stalls in the table above. Done when you know whether the stall moved. Delete the patch in `maaling/` when it is gone.
6. Write the new numbers and their day into the tables of this file. Done when no row of "Page count" or "Memory" is older than the pin. If the stall moved, tell the owner before you change `MAKS_SIDER`.

To compare the output of two versions, build the same `docs/` with each and compare the HTML after you take out the theme file names and the `generator` tag. Between 0.1.7 and 0.1.8 no page of 35,163 differed.
