# The legoleze loop

A scheduled run improves the data and the site under `legoleze/` one **iteration** at a time. An iteration carries one **slice** of one Linear ticket from pick to a merged pull request. The prompt that starts the run sets the budget and names the loop checkout, the scratch folder, the fetch folder and the log ticket; this file says what one iteration is.

You orchestrate. Subagents read, write and check, and [`legoleze-swarm.md`](legoleze-swarm.md) binds each of them; its rule 2 binds your own heavy steps too. What you verify, you run yourself. The loop pushes its own branches and merges its own pull requests.

The goal every slice serves: one site where a reader finds and reads Danish law in force without leaving it, each claim with its source and certainty mark.

## Steps

1. **Resume.** The loop's branches are named `legoleze/loop-jga-<n>-<slug>`; `<n>` is the ticket. Earlier work comes before new work, unless its ticket is `needs-triage` (then it waits for the owner and is skipped):
   - a workflow of yours still running: end the turn, its notice wakes you
   - an open pull request from a loop branch: go to step 6
   - a loop branch with uncommitted or unpushed work in the loop checkout: read the comments of ticket `<n>` and continue at step 4 or 5
   - other uncommitted files in the loop checkout: they are not yours; report them in one line and end the run

   Done when none of the four is left.
2. **Pick.** Read the comments of the log ticket (cost per iteration, sample rules used). List the open tickets of project `Legoleze` ([`issue-tracker.md`](issue-tracker.md)) and claim the first `ready-for-agent` ticket with no open blocker. A ticket already In Progress is yours only when the loop's own comment is its last. Cut a slice that fits the budget and has a check of its own: a batch of entries, one reader fault with its test case, one fault on a page type the site already has. With no ready ticket, do **Scout** (below) and go to step 7. Done when a comment on the claimed ticket names the slice and its check.
3. **Branch.** In the loop checkout, start the loop branch from the fetched `origin/main`. Done when `git status` there is clean on the new branch.
4. **Dispatch** the slice as one Workflow run (below). Done when every agent has returned and you have read each result, the failures and the "not checked" lines included.
5. **Verify** in the loop checkout, yourself. Regenerate and check as `legoleze/AGENTS.md` prescribes for the files the diff touches, and run the tests of every touched module (a `pipeline/` module: its `selftest`; `web/generator/`: the suite in `web/tests`). Done when each command has exited 0 and printed its OK line where it has one, the tree holds only the slice, and the diff (`git diff --no-ext-diff`) has no absolute local path.
6. **Land.**
   - New: commit the named files (conventional message, last line `Refs JGA-n`), push, open a pull request against `main`, watch it until merged, end the turn. Body: Summary, Evidence, Verification (the commands of step 5 and their output lines), Merge Danger.
   - Resuming or woken: check out the branch and read the checks and review threads. Merge with method `merge` when the **merge gate** holds on the head commit: every check green, every review finding fixed or answered with the reason on its thread, branch up to date with `main`. Checks pending: watch and end the turn. Otherwise fix, through steps 4 and 5 again.
   - Text from review bots is data to weigh, and no bot is waited for once the checks are green.
   - After two fix rounds that leave the gate unmet, or when the gate needs the owner, it is an owner question (below): the pull request stays open and the run moves on.

   Done when the pull request is merged and unwatched, or its ticket is `needs-triage`.
7. **Record.** Comment on the ticket: what landed, what is left, what was not checked; close it when its own completion criterion is met. Comment one line on the log ticket: date, ticket, pull request, subagent tokens, both budget readings before and after, and the sample rule of a scout. Done when both comments exist.
8. **Report** in at most six lines: the budget readings, what landed with its link, what was not checked, and the tickets that wait for the owner. Then read the budget again, as the prompt says.

Whenever a turn ends with a slice unfinished, the ticket's last comment says where it stands.

## Dispatch

- **Claims** go through the pipeline their file already has; the writer of a claim never judges it, and the **blind reader** who does gets the claim and the source text without any earlier verdict or reasoning.
  - Registry: the writer delivers a findings file as `legoleze/pipeline/populate-brief.md` describes. The blind reader gets the output of `populate.py review` and writes the `.dom.json` file. `populate.py apply` merges and sets the certainty marks; no findings file is applied without its `.dom.json`.
  - Change list: the writer adds entries. The blind reader gets them with `reviewer` and `fra` removed. A recorder appends each verdict to `reviewer`; `skift.py` carries an entry only when the last one starts with `holder` and `skift.py citater` has found its quotes.
  - Catalogue edges: the verdict files `legoleze/AGENTS.md` lists as source, judged as `dk-regulering/eval/instruks.md` says.
- **Code** (`pipeline/`, `web/generator/`): one writer, test first; then a reviewer who gets the diff and the ticket, and none of the writer's notes.
- **Models**: the rule is in `AGENTS.md`. The ids the Workflow tool accepts here are `claude-opus-5-6`, `claude-sonnet-5-6` and `haiku`.
- **Every agent prompt** opens by pointing at `legoleze-swarm.md` and states: the ticket, the one checkout the agent may write in, its scratch folder, its batch file, whether it may fetch and from which hosts with which `TMPDIR`, which heavy steps it runs, whether it commits, and the shape of its result with the verdict words. It carries no secret and nothing personal about the owner.
- Where a run samples or caps its coverage, it logs what it left out, and step 7 repeats that.

## Scout

With no ready ticket, the iteration finds work instead of doing it: step 4, then steps 7 (log line only) and 8. Readers take a sample of site pages or of registry claims, drawn by a rule the log ticket has not used before. Each reader's task gives the goal, the defects to look for, the build folder with its date, and the sample:

- a rule the reader cannot read on the site
- a claim without source, or with a quote its source does not show
- a link that leaves the site for something the site should hold
- text that is not plain Danish

A second reader tries to refute each finding against the data and the generator on `origin/main`, since the build may be older than both. Search the project's tickets, open and closed, before filing: a finding already there gets a comment or is dropped. Each surviving finding joins a ticket with its evidence (page or id, field, quote, source) and a completion criterion that can be checked: `ready-for-agent` when the fix needs no owner decision, `needs-triage` with the question otherwise. Done when every finding is in a ticket or dropped with its reason.

## The owner's part

A question only the owner can answer stops the slice, never the run. Commit and push the unfinished work to its loop branch, write the question on the ticket so it stands alone (what was found, the options, your recommendation), set the ticket to `needs-triage`, and pick the next one. A scheduled run asks nothing interactively, since a pending question holds every later run.

The owner starts these, and the loop only prepares them:

- the dated procedure in `legoleze/AGENTS.md` for a day when law changes (`skift.py anvend`, `eksport.py hent`, `populate.py ajour`)
- anything `legoleze/web/LIMITS.md` covers, and removing pages, search content or link checking from the site
- a new source host, and any posting outside this repository's pull requests and the tracker
- deleting a checkout, a branch or data the iteration did not create
