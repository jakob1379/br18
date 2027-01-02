# 2. The legoleze registry goes through an ORM, and a worker proposes dated changes

Date: 2026-12-27. Status: accepted.

This record covers the whole direction. The first parts are in place: the models, the first migration, the check in CI and the table of changed claims. The guarded write and `ikraft` followed (migration `0002`); the worker follows in its own pull request.

## Context

`legoleze/dk-regulering/registry.yaml` holds 1,665 nodes, 3,811 edges and 365 gaps. It is a text file in git. People and scripts change it on parallel branches, and review of the data diff in a pull request is the main safety mechanism.

Three problems led to this decision:

- **Fields disappear without a message.** `populate.py` copies fixed lists of fields when it merges a finding, and `build.py` does not reject a field it does not know. A finding with a commencement date passes the check, and the merge then drops the date.
- **There is no safe way to change the shape of the data.** The commencement date (`ikraft`) is the first field to add.
- **Law changes on known days.** The list of dated changes holds 785 entries: 729 for 1 January 2027, 37 for 20 January 2027, 7 for 1 July 2027 and 12 for 1 July 2028. No code can apply it.

## Decision

1. **`registry.yaml` in git is the source of truth.** The database is rebuilt from it on every run and is never committed.
2. **A dated change that nobody approved, or that has an open question, is left out on its day**, together with the rest of its legal change.
3. **The worker runs on GitHub's scheduled runner.**
4. **`main` is protected before the worker gets a key**: a pull request with passing checks is required.
5. **A repealed act stays as a node marked repealed.** Its repeal date stands in the node's note as text; there is no date field for it. Its relations are removed, and a note says which provisions still apply.
6. **A person merges the worker's pull request on a change day**, for now.
7. **A new act enters the registry on its commencement day.** Until then it is only in the list of dated changes.
8. **The field names, the allowed values and the rules get one definition, and the models are built on it.** They were spread over `populate.py` and `build.py`. The smaller first step, to leave them there, was considered and not chosen.

The rest of this record is how that is done.

## The stack

SQLAlchemy 2.1 models with Alembic migrations, on SQLite, in a uv project of their own (`legoleze/pyproject.toml`).

| Candidate | Verdict | Reason |
|---|---|---|
| SQLAlchemy with Alembic | Chosen | It refuses an unknown field. Migrations have a recorded order. It works in plain synchronous scripts |
| SQLModel | No | A table model accepts a misspelt field without an error, which is the fault to remove |
| Django ORM | No | It needs settings and an app around a set of scripts. Not tested |
| Peewee | No | Its migration helpers keep no history of what has run. Not tested |
| Tortoise, Piccolo | No | Built for async code, and nothing here is async. Not tested |
| PostgreSQL in place of SQLite | No | A service to run and back up, for about 10 MB and one writer at a time |

- **One definition in plain Python**, `pipeline/skema.py`: every field, whether it is required, its type and its allowed values. It imports no package, so `build.py` and `populate.py check` can use it and still need only PyYAML. The tables in `pipeline/model.py` are generated from it. The shared rules, their texts and exceptions, and the node types each edge type joins are there too. `build.py`, `populate.py` and the models import it. What only the catalog uses (`CAT_TYPES` and its patterns) and the pattern for working notes stay in `build.py`.
- **One table for each claim field** (`hjemmel`, `url` and so on). The database can then require the fields of each claim.
- **Lists inside a claim stay as JSON.** The database does not look inside JSON, so the column type checks it against the definition.
- **The allowed values are checked by the column type and not by a constraint in the database.** A new allowed value is then one line and no migration.
- **SQLAlchemy is imported only where the database is used.** Scripts that only read keep PyYAML as their only package.

## Nothing is lost

The text is loaded into a new database in memory, built by the migrations, read back and compared, with the order of the fields. If anything differs, or a field is written twice in one object, the command stops. `pipeline/register.py tjek` does this, and CI runs it on the real registry in every pull request.

The models check **form**: fields, types, required fields, allowed values, that an edge joins two nodes that exist, and that no edge or id occurs twice. `build.py` checks **meaning**: sources, the shared rules, working notes and the catalog. `tjek` runs the models and the checks of `build.py` on the registry; the catalog stays with `build.py --check`.

Measured on 2026-12-27:

| | |
|---|---|
| The real registry and 15 other versions of it from parallel branches | Identical after the round trip |
| The site's fixture | Identical |
| In and out of the database | About 2 s |
| The whole check, with reading the file and the checks of `build.py` | 11 s, peak 236 MB |

`build.py`, the generated views, the catalog and the site generator read the YAML as before. The catalog (about 195,000 documents) stays outside the database: it is generated, not edited.

## Changes to the data

- **The YAML diff stays the thing a reviewer reads.** A write keeps the order of the fields, so only changed values move. A table of changed claims (element, field, before, after, sources, certainty) is added beside it, because a hunk in the diff seldom shows which node it belongs to. `pipeline/register.py diff BASE HEAD` prints it, and CI puts it in the job summary of every pull request.
- **Hand edits stay allowed.** CI runs the same check on them.
- **The file is written out in full once.** It has 168 YAML anchors that 357 other places point to, and an edit at one anchor silently changes all of them. That rewrite changes no value and gets its own pull request.

## Migrations

- `meta.skema` in the YAML will say which version the text has. Missing means `0001`. Text is loaded at its own version and then upgraded, so an old branch stays readable.
- A migration describes the database on its own day and does not import the models. A test compares the database the migrations build with the one the models build.
- A migration that changes existing values gets a pull request with no other data change.
- A new meaning gets a new name. Nothing can tell old values from new ones under the same name.
- **A migration is undone with a new migration, not with a revert.** Once the text says `0002`, code that only knows `0001` cannot read it.
- The database is always built new and never upgraded in place.

The first migration after this one adds `ikraft`: the day the act or body that the node points at commenced, with sources and a certainty mark. It is optional, starts empty, and is stored as text with a rule that it is a real calendar day. A new act or body gets its own node, and the old node is set repealed on the day. A reissued order keeps its node, and the day changes with the number.

The same migration adds `identifikatorer.afloeses_af`: a coming document that `populate.py ajour` has found and not moved the node to, with its day and quote, or with the reason the day cannot be read (owner's decision, 30 December 2026). Such a node stays on the document in force. Every run of `ajour` lists the holds, and checks a hold again when it looks the node up, so no hold waits for a person to remember it. A run does not look a node up while the change list has an entry for it that is not applied, or when the page cannot be read.

## The worker

What exists today is a smaller nightly check (option B of JGA-668): the workflow `legoleze-forfaldne.yml` runs `pipeline/skift.py forfaldne`, which walks the due days with the same code as the command that applies them. It fails when an approved entry can be applied and is not applied, and when the registry or the list must be corrected first: a quote not looked up or not found, days that disagree within one legal change, or a registry value that does not match the entry or its journal. An approved entry that waits only for an open question or for another entry is listed and does not fail it; any other reason fails it, also one added later. It writes nothing and has no key. The worker described below, which applies entries and opens a pull request (option A), is not decided.

One command runs the same way in a checkout and on the runner, every night. It keeps no state of its own. The list of dated changes stays a readable text file in git.

An entry is applied only if

1. its day has come and it has not been applied before,
2. its last verdict is that it holds,
3. its quotes were found in the sources,
4. no open question names its element,
5. the registry still has the value the entry expects.

Entries that belong to the same legal change are applied together or not at all. One bad change does not hold back the whole day.

On a change day the worker applies what is due through the models, regenerates the catalog and the views, runs the checks, proves that every changed field belongs to an entry that was due, and opens a pull request. The reviewer confirms for each act that it has not been postponed; the machine cannot know that. Every pull request before the day rehearses all future days in memory, so most errors are found early. If a value no longer matches or a check fails, nothing is written and the job fails. A missed night is made up by the next run.

The worker does not fetch from Retsinformation, does not judge law, does not merge and does not publish the site.

## Rejected

| Option | Why not |
|---|---|
| A live database on a server as the source of truth | A write would count before it was reviewed, and git could no longer merge two branches |
| A lasting copy of the database, with a change log | Git already has the history, and the copy can go stale |
| A database file in git | No readable diff, and no merge |
| One table for all claims | It could not require the fields of each claim |
| Applying dated changes element by element | It can write half a law change: the old bodies closed and the new ones missing, with no error from `build.py` |
| Rewriting the merge code to work on ORM objects now | It risks tested behaviour just before 1 January. The models are the gate that every write passes |

## Consequences

- A field that a script would drop is to become an error. The models alone do not give that: `populate.py` drops a field before they see it, so its check must also reject every field that its merge does not carry.
- Five more packages, in a project of their own. `legoleze/web/` and the repository root do not change.
- A new field takes a line in the definition and a migration, and still a change in every place that shows the field. The models do not find those places.
- **The list of dated changes is the weak point, not the code.** On 25 December, 200 of the 729 entries for 1 January did not hold by their last verdict. What is not ready is left out, and the registry then shows the old law until it is.
- The rules prove that approved text was applied. They do not prove that the text is right.
- GitHub starts schedules only from `main`, so the worker's workflow file must be there.
- **Reconsider a live database if** several people must change the same copy at once, or if the registry must answer "what applied on day X".
