# Goal
- we are making a local clone of https://bygningsreglementet.dk using zensical (formerly mkdocs-material)
- include downloadable files into the local clone as well
- crawling the page recursively should stop at the boundary of the domain i.e. include links to external references e.g. bygningsreglementet.dk has a link to dmi.dk, in which case we should not download any dmi.dk resources.
- we require information parity in non-historical pages of bygningsreglementet, though omitting "historisk" this only aims to clone the current active version of bygningsreglementet.

## development
- execute commands inside the nix devshell using `nix develop -c <command>`
- add programs to devshell in flake.nix when you need them
- use flake.nix to manage the environment
- pick the subagent model per job: Haiku for high-volume checkable work (judging, extraction, classification), Sonnet for well-scoped research, coding and review, Opus for long or hard agentic work; look up the current models in https://platform.claude.com/docs/en/about-claude/models/choosing-a-model
- manage python dependencies using uv (`nix develop -c uv ...`)
- prefer using bash tools over custom python scripts.

## references
use context 7 or the @librarian of simply websearch
- make full usage of the features in [zensical](https://zensical.org/docs/authoring/) to make a similar layout as the origin

## Agent skills

### Issue tracker

Issues live in Linear: team `Jgalabs`, label `br18`, project `Legoleze` for legoleze work. Open issues are the list of what to do next, also after a context compaction. See `.agents/issue-tracker.md`.

### Triage labels

The five default triage labels, in the Linear label group `triage`. See `.agents/triage-labels.md`.

### Domain docs

Single-context, with ADRs in `adr/` at the repo root because `docs/` is the published site. See `.agents/domain.md`.

## Generated site for legoleze

`legoleze/web/` is a second zensical site, about current Danish law, generated from the data in `legoleze/`. It is separate from the br18 clone and has its own uv project. Why it is built this way: [`adr/0001-legoleze-web-one-generated-zensical-project.md`](adr/0001-legoleze-web-one-generated-zensical-project.md).

Run from the repo root:

- Build from the test fixture (small, no LFS): `nix develop -c legoleze/web/build.sh legoleze/web/tests/fixture`
- Build the real data: `nix develop -c legoleze/web/build.sh`. It needs the LFS data (not pointer files) and about 7 GB of memory, takes about 10 minutes from cold, and runs on a machine, not in CI.
- Check that build: `nix develop -c uv run --project legoleze/web --locked python legoleze/web/tests/kontrol.py legoleze/web/build/site legoleze`
- Look at the result: `nix develop -c http-server legoleze/web/build/site`, then open the address it prints.
- Test (CI runs the same): `nix develop -c uv run --project legoleze/web --locked python -m unittest discover -s legoleze/web/tests`

`build.sh [DATA_DIR] [BUILD_DIR]` writes to `legoleze/web/build/` by default, which git ignores. Never commit generated pages.

A value the generator does not know stops the build and is named in the error. Add it where it belongs:

- document type: its layer in `LAG` in `legoleze/web/generator/data.py` and its label in `legoleze/web/generator/etiketter.py`
- any other label (node type, edge type, method and so on): `etiketter.py`
- topic: `legoleze/dashboard/omraader.json`; a registry domain tag that is not a topic slug also needs a line in `EMNER_AF_DOMAENE` in `etiketter.py`
