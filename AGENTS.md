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
- stay inside the usage limit: before dispatching subagents or workflows, run `timeout 25 ai-usagebar usage --json` on the host (it is the user's own tool, not in the devshell, and needs the sandbox disabled) and, in the entry whose `id` is `anthropic`, compare `percent` with `elapsed_percent` on `Weekly (7d)` and `Fable (7d)`. Dispatch only while `percent` is below `elapsed_percent` on both. Go past that line only when the user explicitly says so; when the command fails, dispatch nothing and say so. The backlog agent's pull request review runs are exempt: they start their reviewers without this check.

## testing
- CI runs `nix develop -c uv run python -m unittest discover -s tests`.
- `tests/test_audit_br18_parity.py` takes 2 to 3 minutes; the other test files take about a minute together. Run the files as separate jobs with `ls tests/test_*.py | xargs -P4 -n1 nix develop -c uv run python -m unittest`, and pick single tests in the slow file with `-k <name>`.
- `tests/test_theme_contrast.py` and the parity audit start Chromium from `CHROMIUM_PATH`, which the devshell sets: run them through `nix develop`.
- to test the parity audit without Chromium, write each origin record with `cache_file()` and pass `--offline`.
- to run `scripts/regenerate_docs.sh` on a small project, use `RegenerateTest` in `tests/test_regenerate_docs.py`.
- `scripts/link_references.py` never changes a link that is already there. After removing a heading, search for links to its id, turn them back into plain text and run the script again.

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

### Legoleze subagents

Before dispatching a subagent for legoleze work, give it `.agents/legoleze-swarm.md`.

## Generated site for legoleze

`legoleze/web/` is a second zensical site, generated from the data in `legoleze/`. Commands and rules: `legoleze/AGENTS.md`.
