# 3. The legoleze site stays one build until a measurement shows that it does not fit

Date: 2026-12-30. Status: proposed.

## Context

The harvest of law texts is finished. With all of them the site has the same pages as before, 35,163, but 564 MB of Markdown instead of 345 MB. The page count is far below the stall at about 63,500 pages. Memory is what may force a split.

**One build did not complete in two hours under the low limit set, in one run on a machine that was not idle. Whether it completes under the high set is not known.** Two cold builds were run on 2026-12-30, both under the low set (6 GB cap). The first was stopped by a fault in `maaling/maal.sh`, since corrected. The second reached `MemoryHigh`, filled its swap and almost stood still: no HTML page after about 6,770 s of the Zensical step, no kill by the memory limit, 6,153 MB of memory and swap in use when the two-hour limit of the agent's shell stopped it. The numbers are in `legoleze/web/LIMITS.md`. By the rule there a whole build would take about 6.3 GB. That is an estimate from one point, and the peak may be higher: the second run held 6,153 MB before it had written one HTML page.

## Decision

1. **Keep one build for now.** [ADR 0001](0001-legoleze-web-one-generated-zensical-project.md) stands.
2. **Correct `maal.sh` and measure again before anything is split.** One cold build that completes under a limit set of `build.sh` means one build is enough under that set. The caps in `build.sh` are not raised.
3. **If the build is killed under both limit sets, split it in two with joined output**, as below. That needs the owner's yes first, as `LIMITS.md` requires.
4. **If it completes under the high set (8 GB cap) and is killed under the low set (6 GB cap), the owner decides** between a site that builds only when 9 GB is free, which is when `build.sh` picks the high set, and the split. The estimate of 6.3 GB points at this case.

### Which point the second measurement meets

None as it is worded. Point 2 is not met: the build did not complete. Points 3 and 4 speak of a build that is killed, and this one was slowed, not killed. In effect the build did not complete under the low set in two hours, which is close to the first half of points 3 and 4. The other half, a build under the high set, is not measured: the owner allowed that run only after a kill, and only with 9 GB available.

**The owner decided on 2026-12-30** to test another site generator first: a simple build of this corpus with Astro or another framework suited to its size. No build under the high set and no split is started before that test reports. Until then point 1 stands, and the harvested texts are not merged into `main`.

## The split, if it is needed

| | Build A | Build B |
|---|---:|---:|
| Pages in full | `dok/lta-*` (Lovtidende A), 14,906 | all other pages, 20,257 |
| Markdown | 341 MB | 223 MB |
| Stub pages for the other build | 20,257 | 14,906 |
| Expected memory | about 4.6 GB | about 3.6 GB |

The memory is estimated with the rule in `LIMITS.md`: about 1.9 GB for 35,163 pages and about 8 MB for each MB of Markdown. The text on the stub pages is not counted. The builds run one after the other, so the higher number is what the machine needs.

Of the 555,000 links between pages, 242,000 (44%) cross this border, 96,000 of them to an anchor. The split is therefore built on **stub pages**: each build has every page of the site at its final path, but the pages of the other build hold only their title and the anchors. The outputs are then joined, and each page is taken from the build that has it in full.

| | How it survives |
|---|---|
| Addresses | Every page has its final path in both builds |
| Menu | Both builds use the same `zensical.toml`, and every page in the menu exists in both |
| Link checks | Each link stands in full in one build, and its target is there as a page or a stub with its anchors. `--strict` checks it as today, provided that the generator writes the same anchors on the stub as on the page |
| Search | One index: from each build the `items` of its own full pages, joined in one `search.json`. The format is undocumented, so a test must compare the count and the entries with a single build |
| Sitemap | Both builds list every page, so one of the two is used |

Nothing of this has been built. A trial on the test fixture, compared page by page with a single build, comes before a build on the real data.

## Rejected

| Option | Why not |
|---|---|
| Split now | It pays the costs below for a need that is not shown |
| Joined output without stub pages, the idea in `LIMITS.md` as it stands | 242,000 links would point to pages outside the build, and `--strict` could not check them |
| Separate sites with a search index each | A reader would have to know which site a document is in. ADR 0001 rejected it |
| Raise the memory caps | The machine has 14 GB, shared with other programs |
| Leave out the longest texts | It may avoid the split, but the reader loses law text. It is the owner's choice, and is not measured |

## Consequences

- A build with all texts did not complete in two hours under the low limits. It holds the build lock until someone stops it. The harvested texts are not on `main`.
- The generator takes 306 to 380 s with all texts, against 111 s on 2026-12-23, whatever the number of builds.
- A split runs the Zensical step twice, needs the same Zensical version in both, and makes the site depend on the format of `search.json`. ADR 0001 avoided that dependency.
- When a build under the high set is measured, this record is accepted with one build, or rewritten with the split as the decision.
