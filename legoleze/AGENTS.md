# legoleze: working conventions

A map of Danish authorities and legal sources. `MANIFEST.md` says what each file is; the `meta` block of `dk-regulering/registry.yaml` says how the data was made and what its limits are. Read the part that covers your area before you change it.

The site in `web/` is generated from this data: a new field, type or label can stop its build. The site's tests read only their fixture, so after such a change run the site's generator on this data (LFS files, not pointers), from the repo root: `nix develop -c uv run --project legoleze/web --locked python legoleze/web/generator/generate.py legoleze legoleze/web/build`.

## Source and generated files

- **Source**: `dk-regulering/registry.yaml` (the registry, written only by `pipeline/populate.py`, `pipeline/skift.py` or by hand), `pipeline/`, `raw/`, `raw/populate/2026-12-17-foraeldede-kanter.tsv` (the hand-kept list of stale catalog edges, see below), `dk-regulering/eval/rettelser.json`, `dk-regulering/eval/instruks.md`, `dk-regulering/eval/aendringer-domme.jsonl` (verdicts; re-judge an item by appending a line with `runde`, the last line per `slags` and `id` counts; a verdict given after 2026-11-28 carries its day in `dato`), `dk-regulering/eval/genfinding.jsonl` (the recall measures: per measure a header line without `id` and one line per judged item; `eval.py maal` computes the numbers from it, and a measure is re-measured by replacing its lines), `dashboard/mangler.json` (one line of JSON; keep it one line).
- **Generated**: everything under `dk-regulering/katalog/`, `dk-regulering/README.md`, `huller.md`, the diagrams, `reguleringskort.html`, `intermediate/registry/`, `dk-regulering/eval/README.md` and `facit.jsonl`. Change the generator, then regenerate.

After a change, regenerate in this order and commit the result with the change:

1. `tekst.py indeks` when `tekst.py` changed what the text index holds (offline, about a minute)
2. `eksport.py katalog` when the registry's nodes, the readers or the catalog code changed (`build.py` stops when a node's `katalog_id` and the document's `registry_ids` disagree)
3. `eval.py saml` then `eval.py maal x` when answers, corrections or catalog edges changed
4. `bash pipeline/views.sh`
5. `python dk-regulering/scripts/build.py --check` must print `OK`

## Running things

Run from `legoleze/`, with this prefix for every Python script and for `views.sh`:

    env UV_CACHE_DIR=$TMPDIR/uv-cache uv run -q --offline --no-project --with pyyaml==6.0.3 python pipeline/corpus/eksport.py katalog
    env UV_CACHE_DIR=$TMPDIR/uv-cache uv run -q --offline --no-project --with pyyaml==6.0.3 bash pipeline/views.sh

`pipeline/register.py` puts the registry through the database and needs SQLAlchemy, so it runs in the uv project of this folder (`pyproject.toml`). The first run in a checkout needs network access (`pypi.org`, `files.pythonhosted.org`); after that, add `--offline`:

    env UV_CACHE_DIR=$TMPDIR/uv-cache uv run -q --project . --locked python pipeline/register.py tjek

`tjek` loads `registry.yaml` into a new database in memory, reads it back and stops if anything differs, if a field is unknown, missing, of the wrong type or written twice in one object, or if `build.py` finds an error. It changes nothing, and CI runs it on every pull request. The fields, the allowed values and the rules are in `pipeline/skema.py` (plain Python; `build.py` and `populate.py` import it, and the tables in `pipeline/model.py` are generated from it). A new field on a post or claim takes a line there and a migration in `pipeline/migrationer/versions/`; a new allowed value takes only the line. A field that a findings file may fill in also goes in `VALUE_KEYS` there. Why: [`adr/0002-legoleze-registry-through-an-orm.md`](../adr/0002-legoleze-registry-through-an-orm.md).

`register.py skriv` writes `registry.yaml` out in full through the models, in the form `populate.py` writes (no anchors or aliases, no value changed). It writes nothing when `tjek` would fail.

`register.py diff BASE HEAD` compares the registry in two git revisions and prints a Markdown table with one row per changed claim: what happened, the node, relation or gap, the field, before, after, sources and certainty mark. Removed claims come first, then claims that lost a field. It stops if its rows do not turn the old registry into the new one; the order of posts and fields is not compared. On a pull request CI puts the table in the job summary (job `check-registry`) with `--resume`: a value over 300 characters is cut to the place that changed, a cell holds at most 12 lines, and rows that do not fit in 900 kB are left out from the end, with their number stated above the table. Without `--resume` everything is printed.

Each script lists its commands in its docstring and has a `selftest` command. New logic gets a case in the module's `selftest`; run the selftest of every module you touched. Lint with `nix develop -c ruff check <files>`; `dk-regulering/scripts/build.py` has two old findings that stay.

## Changes that take effect on a known day

`pipeline/skift.py` brings the entries of the change list (`SKIFTELISTE` in `populate.py`, part `skift`) into the registry on their day. An entry is applied only when its day has come, its last line in `reviewer` starts with `holder`, all its quotes were looked up and found word for word, no question in `aabne` names its element or an end of its relation, and the registry still holds its `nu`. Entries of one legal change (`grupper` in the script says how they are found) are applied together or not at all. An entry can name its legal change itself in `lovaendring`; the command stops on two names that differ only in punctuation or case, and the report lists an entry that is alone under its name. When the entries of one change have different days and no quote names the day of the odd one, `dato` is probably mistyped: the whole change is held back, and the report names that entry. A wrong `dato` that is another real day of the same act is not held back, but the report lists an entry whose quotes name another planned day and not its own: check those by hand. The five conditions are in the decision record named above.

It runs from the repo root like `register.py`. `nix develop` gives each command a new `TMPDIR`, and with it an empty page cache and another fetch lock, so set it back:

    nix develop -c env TMPDIR="${TMPDIR:-/tmp}" uv run -q --project legoleze --locked python legoleze/pipeline/skift.py proev --alle

- `proev [DAY]` rehearses in memory and prints each entry that would be applied, and each that is held back and why. With `--alle` it also takes every later day in the list. CI runs it on every pull request, once as it is and once with `--laeser`, so entries whose quotes are not looked up yet are checked too. It puts both results in the job summary and warns there about approved entries whose day has passed. Exit code 1: an approved entry matches neither `nu` nor `ret_til`, or the registry fails a check afterwards. Entries that are held back are not an error.
- `citater` looks up every quote in `skift` and records the result on the quote (`opslag`). It fetches about 100 pages (20 minutes; see the rules below); `--kun-cache` fetches nothing. A quote that is edited afterwards counts as not looked up.
- `--laeser` (on `proev` and `anvend`) lets a reader's `holder` stand in for a quote that was not looked up. A new relation or claim is then marked `sandsynlig` instead of `verificeret`, and an existing one that the entry changes goes from `verificeret` to `sandsynlig`, unless the list gives the mark itself. The default is the strict reading.

On the day a person does this, from top to bottom. `skift.py` and `register.py` run from the repo root as shown above; the other commands run from `legoleze/` with the prefix under "Running things".

1. **Look up the quotes.** `skift.py citater`. Look for `0 ikke genfundet, 0 uden opslag`. Commit the list.
2. **Rehearse.** `skift.py proev`. Look for `Kontrol af registeret bagefter: OK.` and read each reason under `Lovændringer, der holdes ude`. An entry whose last line in `reviewer` is `ikke-kontrolleret` holds its whole legal change back until a second reader has added a verdict. Check for each act that it was not postponed, and for a bill named in an entry that the act is published.
   - **Read the open questions again.** Look up what each question in `aabne` waits for (`hvad_afgoer_det` and `laesning` say what). On 1 January 2027: look up BEK nr. 1292/2007 again, and look for an order under lov nr. 1303/2026. An answered question moves to `afgjorte`, and the entries it needs are written and read by a second reader. For the doping cases that includes a new entry that removes the gap about them, with the text the gap then has as its `nu`: entry 294 only rewrites the gap.
   - **Check the gap texts that describe other entries.** A gap text with its own `lovaendring` does not wait for the entries it describes. On 1 January 2027: entry 302 says that the registry has moved to the successors (BEK nr. 1181/2026, lov nr. 1274/2026 and lov nr. 1272/2026), and entries 297, 298 and 859 say that only acts repealed later are left. If an entry that repeals or replaces one of the acts named in their `nu` is held back or postponed (the `nu` of entry 302 is empty: its acts are in the `nu` of entry 857, which removes the old gap), add a line `ikke-kontrolleret: ` with the reason to `reviewer` on the gap entry, so it is held back too, and rehearse again.
3. **Apply.** Start from a clean checkout. `skift.py anvend` writes `registry.yaml` and the journal `raw/populate/DAY-skift.kontrol.json`. Look for `poster ført ind`; if a check fails, nothing is written. Commit the two files before anything else, and before every later run. If a run was cut off, see below.
4. **Read what changed.** `register.py diff HEAD^ HEAD`, after the commit: it reads commits, not the working tree. Look for claims that were removed or lost a field.
5. **Edit `meta` by hand.** `skift.py` changes only nodes, edges and gaps (and the stamp `meta.opdateret`). Search `meta.metode` and `meta.begraensninger` in `registry.yaml` for the day, and correct each text that speaks of it as coming. Then `register.py tjek` must print `OK`. Commit.
6. **Fetch the export again.** `python pipeline/corpus/eksport.py hent`: about 90 calls, at least 16 minutes, only between 03:00 and 23:45 Danish time. Inside `nix develop`, set `TMPDIR` back as shown above for `skift.py`: the cache and the fetch lock are there. Without it the repealed documents still read "Gældende pr." the old day, because a hold ends only on an export fetched on or after the day of repeal. Look at `intermediate/corpus/eksport/hentet`: it must hold the day or later. If it is earlier, some answers came from the 7-day cache: run it again when they are more than 7 days old. If the command stops halfway, run it again; the answers it got are cached. Do not run it between 25 December 2026 and the day: its answers stay in the cache for 7 days and `hentet` is the oldest answer's day, so a fetch on 30 December would keep the holds until that cache is a week old. Do not run the catalog after a fetch that stopped halfway: the export files are then mixed and `hentet` still holds the old day.
7. **Rebuild the catalog.** `python pipeline/corpus/eksport.py katalog` (2-3 minutes). Read its numbers: the documents that turned historic, and the flagged documents whose later document is not fetched (fetch those as described under "Status of a catalog document", then run this step again). `intermediate/corpus/eksport/klassifikation_job.json` lists new documents without a ministry or topic; the answers go in `klassifikation.json`. The line `status gældende → historisk` leaves out documents that did not come from the first harvest: count the holds that ended in the list of held documents instead (on 1 January 2027 a rehearsal gave 354 ended and 11 left). The remaining holds end on 4 January, 20 January, 1 February and 1 July 2027 and 1 July 2028: repeat steps 6 to 11 on or after each of those days.
8. **Evaluation.** `python pipeline/corpus/eval.py saml`, then `python pipeline/corpus/eval.py maal x`. Look for numbers that moved in `dk-regulering/eval/README.md`, and explain them.
9. **Views and check.** `bash pipeline/views.sh`, then `python dk-regulering/scripts/build.py --check` must print `OK`. Before `views.sh` it always reports stale files. Commit.
10. **Site.** Build the real data and check the build, both as under "The generated site". Open the page of a repealed document, of a new one and `om/huller/`.
11. **Pull request.** An ordinary one that lists what was held back and why.

`anvend` writes both files beside the real ones, checks them, and swaps them in one after the other; a run that fails before the swaps writes nothing. If it is cut off between the two swaps, the registry is changed and the journal is not: it is still as committed, or missing if this was the day's first run. Put the registry back to the last commit (from the repository root: `git checkout -- legoleze/dk-regulering/registry.yaml`), leave the journal alone, and run it again. Without a commit after each run, putting the registry back also removes what an earlier run applied, while its journal still says it is applied, and those entries are then held back. A second run changes nothing, and what was held back is applied by a later run once it passes.

## Fetching from Retsinformation

- Every call goes through `populate.get`: one call per 10.5 seconds under a lock shared by all sessions, cached for 7 days. A second fetching job waits for the first; plan for it.
- Fetch only between 03:00 and 23:45 Danish time.
- Use only addresses and API routes that already appear in the code or that a fetched page links to. When a source cannot be found, write "ikke fundet".
- Keep the client's own User-Agent.
- A command that fetches needs the host allowed in the sandbox (`www.retsinformation.dk`).
- `populate.py ajour` does not look up or change a node while the change list (`SKIFTELISTE` in `populate.py`, part `skift`) has an entry for it that is not applied, that is, while the registry still holds the entry's `nu`, or while the entry's day has not come and the registry does not hold its `ret_til`. The node's edges, and an edge with such an entry of its own, are left alone too. The journal names them with `venter_paa_skift`. An entry whose day has come and that matches neither `nu` nor `ret_til` holds nothing back; the journal and the output name it with `skift_passer_ikke`, and a person decides whether it was applied.

## Claims in the registry

- Every node and edge has a source and a certainty mark: `verificeret`, `sandsynlig` or `ukendt`. `verificeret` needs a verbatim quote that `populate.py apply` has checked against the source.
- Edge types: `ressortansvar`, `delegation`, `hjemmel_for`, `udsteder`, `klageinstans`, `domstolsproevelse`, `tilsyn`, `implementerer_EU`, `henviser_til`. A `klageinstans` edge between authorities runs from the complaint body to the deciding body.
- `domstolsproevelse` is court review of a decision by an authority or board, and runs from the court to the body or the act. It is not a complaint: use it only where an act gives a special route (a named court, a deadline, a right to demand the case brought, or a duty on the authority). The from-node is the court the act itself names: "domstolene", or "retten" where the act does not show which court, is `dom-domstolene`; never the district court by way of retsplejelovens § 224. An appeal from one court to another stays `klageinstans`.
- An abolished or renamed body is recorded on its successor with "tidligere navn".
- `adgang`, `licens` and `opdatering` of a law, order, circular, guidance document or EU act at its official publisher follow a shared rule (the claim's field `regel`; its sources may include the document's own page), unless the claim has its own source and no `regel`. `meta.felter.regler` states the nine rules with their evidence; `REGLER` in `pipeline/skema.py` holds the condition of each, and `REGEL_UNDTAGELSER` and `REGEL_IKKE_SAT` list the exceptions; `populate.py` sets the rule on a new node by the same condition. An exception excuses only its own breach. `build.py` stops on a claim whose value differs from its rule, on a rule outside its condition, and on a claim that has neither the rule nor a source. A rule text is changed on all its nodes and in `RULE_TEXT` in `pipeline/skema.py` at once. "Ikke relevant" is a habit of the registry, not one of these rules, and is not checked.
- Registry text is in Danish.
- Everything a reader sees (names, notes, descriptions, gap topics and texts) is plain Danish without ticket numbers, file paths or file names, tool, agent, model or run names, graph terms or notes joined with " | ". The trail behind a text goes in the `proveniens` list on the node, edge or gap (`fil`, `felter`, `tekst`; not shown on the site) or in the findings file's `noter`. `build.py`, `populate.py apply` and `populate.py huller` stop on the common forms of a working note (the pattern `ARBEJDSNOTE` in `build.py`); the pattern does not catch every wording, so read new text too.
- `populate.py apply` writes the findings file's `omraade` as the edge's domain tag; replace it with real domain tags afterwards.
- A data gap that stays open goes in the registry's `huller` list. A gap is settled through a status file and `populate.py huller`, and is removed only when every claim it rests on is `verificeret`.

## Status of a catalog document

- `status.vaerdi` follows the flag in Retsinformation's export (`Historisk`), with one exception. Retsinformation sets the flag when the repealing order is issued, not when the repeal takes effect, so `eksport.py katalog` keeps a flagged document `gældende` ("hold") while the repeal lies after the day the export was fetched. The document then has `status.ophaeves`: `dag` (the day the repeal takes effect), `vaerdi` (the repealing document), `historisk_markeret` (the day of the flag), `kilder`, `sikkerhed` and `metode`. A hold read from the repealing text (`metode` `ophaevelsesbestemmelse`) also has `paragraf`, `ophaevelse` and `ikrafttraeden` (the wording read). An amending order held with the order it amends (`metode` `aendret-forskrift`) has `foelger` (that order) instead of those three: `vaerdi`, `dag` and `kilder` are copied from that order's hold, and `historisk_markeret` is its own. When a minister sets the day for the repealing paragraph, the day comes from the fetched commencement order that puts exactly that paragraph in force, and `sat_i_kraft_ved` names the order. Whatever reads `status.vaerdi` follows without more.
- A hold on a document's own repeal needs a fetched text of a valid document that repeals the whole document by number and date, and one readable day. The day is never guessed: without it the document follows the flag. Three wordings count only when Retsinformation's own fields also link the two documents: a wrong day with the right number and year, a citation without a number ("cirkulære af 14. april 2021", "BL 9-15, 5. udgave af …"), and, outside Lovtidende, "erstatter", "afløser" and "bortfalder". A hold without a right number and date is `sandsynlig`. A guidance document that replaces another without naming a day gives no hold. A law with a newer valid consolidation is not held. An amending order that is flagged on the same day as the held order it amends, or on or after the day the repealing document was issued, is held with it (`foelger`, `sandsynlig`), so the held order keeps its amended preamble, footnotes and names.
- The hold ends by itself in the first catalog run on an export fetched on or after `dag`. The catalog run's numbers list the held documents, every document that turned historic in that run with the reason it was not held, and, whatever the catalog said before, every document flagged in the last half year where Retsinformation names a later valid document that is not fetched. To give such a document its hold, fetch the text of the repealing document with `tekst.py hent ID`, then run `tekst.py indeks` and `eksport.py katalog`.
- On the site a held document's page says from which day it is repealed, by which document, and that Retsinformation already shows it as historic (`ophaevelse` in `web/generator/dokument.py`). For an amending order with `foelger` it says that the end is an assumption: the repealing document does not name it.
- Retsinformation moves its field for the legal basis to a new act when that act is issued. A `hjemmel_for` edge from a document that commences after the status day has `gyldig_fra` with the day, and the site shows it on the row.
- Compare with the catalog as it was before the export was refreshed: a run writes over its own input, and edges to a document that turns historic are lost.

## Catalog edges read from a document's text

- An edge describes the text as issued. `senere_aendret_ved` lists later amending acts (Retsinformation's list also names the repealing document; for a held document it is left out), and `dokumentstatus` marks an edge on a document that is no longer in force.
- Two fields mean the edge follows a later amending act that is fetched and in force: `omdoebt_ved` (a body renamed throughout the document or in named paragraphs; then only sentences in those paragraphs follow) and `affattet_ved` (a new preamble or title footnote, a change to part of one that alters which laws, paragraphs or EU acts are named, where the field names the first amending act applied, or a reworded provision from the list of stale edges). On an edge from Retsinformation's field whose provisions were read from the new preamble, the amending act is listed in `kilder` after the document's own page. A document whose title footnote was replaced or repealed carries the amending act in the document field `titelfodnote_affattet_ved`, also when the new footnote gives no edge.
- Commencement is read per clause of the amending act, never guessed: a clause counts only when its date can be read from the act (or, where the minister sets the date for the whole act, from a fetched commencement order) and is not after the day the export was fetched. A dated effect rule for the clause or the whole act ("har virkning fra den …", "finder anvendelse fra den …") delays the clause; it is not a commencement. The catalog run's numbers list the amending acts with a clause that does not count.
- A complaint, supervision or court-review edge that a later amending act made wrong in a way the reader does not follow (a provision repealed or reworded, a role moved to another body) is corrected by hand in `raw/populate/2026-12-17-foraeldede-kanter.tsv`: one row per edge with the amending acts and their wording. `eksport.py katalog` removes the edge and lists it in the document field `foraeldede_kanter`. Give a row a new sentence only when the amending act is in the text layer and holds the sentence verbatim; then the new body gets the edge unless it already has it. Otherwise record only the new body (`ny_node`). The catalog run stops on a row whose edge no longer exists: fix or delete the row, for example when the reader now follows the change itself.
- The evaluation's answer key is the text as issued, so `eval.py maal` holds a document out of a measure when its edges carry one of those two fields, when the document row lists a removed edge of the measure's type in `foraeldede_kanter` or, for `implementerer_EU`, when the document row has `titelfodnote_affattet_ved`. The measure "hjemmel_for, kun Retsinformations felt" and the measures against the registry keep all documents. What the catalog reads from amending acts is judged in `dk-regulering/eval/aendringer-domme.jsonl` instead; `eval.py maal` counts that file in the evaluation README.

## Git

Large files are in Git LFS, so run git inside the dev shell, outside the sandbox:

    nix develop -c bash -c 'git add legoleze && git commit -q -F <message file>'

Stage `legoleze` (or named paths), never everything. Conventional commit messages. Pushing is the user's step.

## The generated site (`web/`)

`legoleze/web/` is a second zensical site, about current Danish law, generated from the data in `legoleze/`. It is separate from the br18 clone and has its own uv project. Why it is built this way: [`adr/0001-legoleze-web-one-generated-zensical-project.md`](../adr/0001-legoleze-web-one-generated-zensical-project.md).

**Limits**: before you change the Zensical version, the number of pages, what search covers, or how many builds make the site, read [`web/LIMITS.md`](web/LIMITS.md). It has the measured page-count stall, memory and time, what Zensical offers for several builds, and the upgrade test.

Run from the repo root:

- Build from the test fixture (small, no LFS): `flock /tmp/legoleze-web.lock nix develop -c legoleze/web/build.sh legoleze/web/tests/fixture`
- Build the real data: `flock /tmp/legoleze-web.lock nix develop -c legoleze/web/build.sh`. It needs the LFS data (not pointer files) and about 5 GB of memory, takes about 10 minutes from cold and 6 minutes warm, and runs on a machine, not in CI. Zensical's `.cache` in the output folder is kept between builds; `build.sh` removes it when `uv.lock` is newer, and deleting it is always safe.
- Memory limit: where systemd's user manager is reachable (outside the command sandbox), `build.sh` runs itself in a scope with `MemoryHigh=7G`, `MemoryMax=8G`, `MemorySwapMax=2G` and `CPUQuota=400%`, in the slice of its caller. When `MemAvailable` in `/proc/meminfo` is below 9 GB at the start, it uses `MemoryHigh=5G`, `MemoryMax=6G`, `MemorySwapMax=1G` instead, where a cold build completes with no room left (its swap allowance fills). It prints the set it chose. A build that the limit kills is a result: report it, do not raise the limit and retry. Ask the user before going above 8G. The agents' slice has its own `MemoryHigh` of about 9 GB, shared with every agent: do not change it.
- One at a time: run every full build, and every test run (the tests call `build.sh`), under the lock `flock /tmp/legoleze-web.lock <command>`, across all checkouts on the machine. Tell every subagent both rules.
- Check that build: `nix develop -c uv run --project legoleze/web --locked python legoleze/web/tests/kontrol.py legoleze/web/build/site legoleze`
- Look at the result: `nix develop -c http-server legoleze/web/build/site`, then open the address it prints.
- Test: `flock /tmp/legoleze-web.lock nix develop -c uv run --project legoleze/web --locked python -m unittest discover -s legoleze/web/tests` (CI runs the same without the lock: a runner holds one job)

`build.sh [DATA_DIR] [BUILD_DIR]` writes to `legoleze/web/build/` by default, which git ignores. Never commit generated pages.

A value the generator does not know stops the build and is named in the error. Add it where it belongs:

- document type: its layer in `LAG` in `legoleze/web/generator/data.py` and its label in `legoleze/web/generator/etiketter.py`
- any other label (node type, edge type, method and so on): `etiketter.py`
- topic: `legoleze/dashboard/omraader.json`; a registry domain tag that is not a topic slug also needs a line in `EMNER_AF_DOMAENE` in `etiketter.py`
