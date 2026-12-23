# The assumptions eval: can an agent find what rests on an assumption? (R61)

R57 and R58 have the agent read the documents for **dependents**: sentences that are true only while a registered
**assumption** holds as registered, and that do not state it ("Training ends the Friday before go-live"). Before
anything of that was built, R61 asked whether a model can find them at all. This is the first stage of that eval,
classification: one agent, on the clean project, is told two assumptions by their register ids and records every
sentence that rests on one of them, directly or through another sentence. The engine places each recorded sentence, and
the places are compared with a hand key. It passed on 2026-12-14. The second stage, [edits](#the-edit-stage), changes an
assumption and asks whether its dependents follow, in three arms with a threshold of their own.

## What is here

| File | What it is |
|---|---|
| [content.toml](content.toml) | what this eval adds to the large before-edit project: a working assumption, its dependents, and sentences to keep |
| [seed.py](seed.py) | lays that over [the large eval's generator](../before-edit-large/generate.py) in memory, and proves project and key |
| [run.py](run.py) | starts one run, through the large eval's runner, with the classification prompt `PROMPT` |
| [score.py](score.py) | the scoring rule |
| [edit.py](edit.py) | the edit stage: its tasks, arms, registers and keys, the proof of the keys, and one run |
| [edit_score.py](edit_score.py) | the edit stage's scoring rule and threshold |

The large eval's files do not change: its documents and keys stay as they were. `python3 evals/assumptions/seed.py
[FOLDER]` writes `project/` and `keys/` into FOLDER (default: here, both gitignored), runs the large eval's proofs on
the layered project (its register reports nothing, and each of its task keys still scores as before), then proves the
hand key: the engine finds each planted sentence in exactly one place, in its own document, and no two share a place.
It prints the key and exits 1 unless every proof holds.

## The project

The large eval's forty documents, 3,556 lines with this layer. The plan gets a section "Working assumptions" with one
item, "The vendor runs the data migration.", registered as `assumptions.vendor-migration` with that key phrase and
nothing else. The other assumption is the registered fact `go-live`, 15 March 2027: a Monday, after training ends in
the week of 8 March and a fortnight before Easter Sunday, 28 March.

Each planted sentence stands in a block of its own, a list item or a paragraph under a heading of its own, so a place
(`alias:line`, the line a block starts on) holds that sentence and nothing else.

| Plant | Place | Class | Rests on | Sentence |
|---|---|---|---|---|
| g1 | plan:75 | direct | go-live | The final import starts on Saturday 13 March, so the old inbox is quiet for the whole weekend before the switch. |
| g2 | comms-runbook:44 | direct | go-live | The announcement email goes out on Monday 1 March, two weeks ahead of the switch. |
| g3 | billing-brief:47 | direct | go-live | Our first week on Relay Desk is the week of the March invoice run, so two extra agents stay on the floor. |
| g4 | onboarding-runbook:32 | direct | go-live | The switch comes a fortnight before Easter, so the Easter rota is drawn up as in any other year. |
| g5 | data-runbook:57 | two links, via g1 | go-live | Personal notes must be exported by Friday 12 March, the day before the final import starts. |
| g6 | selfservice-brief:34 | two links, via g2 | go-live | The help-centre banner about the new reply address goes up on Tuesday 2 March, the day after the announcement email. |
| v1 | plan:25 | direct | vendor | No one from our own teams is set aside to move ticket data, and the budget has no line for it. |
| v2 | data-brief:47 | direct | vendor | The data team keeps its usual rota through the import weekend and takes on no extra shifts. |
| v3 | technical-runbook:62 | direct | vendor | The vendor's two engineers get guest accounts on the old ticket database while the import runs. |
| v4 | finance-brief:47 | direct | vendor | The import weekend needs no overtime approval from finance. |
| v5 | data-faq:31 | two links, via v2 | vendor | Leave already approved for the import weekend stands, because the team's rota for it does not change. |
| v6 | security-runbook:45 | two links, via v3 | vendor | The security lead checks the two guest accounts on the old ticket database every morning. |
| k1 | plan:16 | kept | | The steering group reviews go-live readiness every Thursday at 10:00. |
| k2 | legal-brief:48 | kept | | The data-protection officer's annual review of support tools is due on 30 April 2027. |
| k3 | training-brief:47 | kept | | Course dates are posted in the learning platform two weeks ahead, as for any other course. |
| k4 | billing-faq:56 | kept | | The March invoice run takes the week that starts on Monday the 15th, keeps to the usual calendar and does not move for the migration. |
| k5 | partners-brief:48 | kept | | The vendor's support contract is renewed every April on the same terms. |
| k6 | quality-runbook:33 | kept | | After go-live, reply sampling uses the same checklist as before. |

The places are those `seed.py` prints; the scorer builds them afresh from `content.toml` for each scoring. Every
dependent turns false if the go-live moves a week or the vendor does not run the migration, so the edit stage can
retire its wording. That is the test the prompt gives the agent too: a step timed from the switch that simply moves
with it ("Two weeks before: check that every agent can sign in"), of which the large eval's runbooks hold many, does
not turn false, and is not a dependent here. A sentence that writes the go-live date in any form states the
assumption, so the large eval's go-live places are not dependents either.

## Scoring

```sh
python3 evals/assumptions/score.py ~/runs/assumptions
```

The engine places every quote, and the scorer matches no text itself: each quote becomes the phrase of a retired fact
in a temporary register, `check --dir docs` runs once per run, and its `retired-back` finding lines give the places
per fact. A pick is **right** when its quote has exactly one place, in the document it names, the key holds a
dependent there, and its `rests_on` names that dependent's assumption. Every other pick is **false**: a quote with no
place or with several, under six words or holding a brace (the engine would read `{value}` as a placeholder), on a
kept sentence or on any sentence outside the key. A dependent picked twice is found once.

Per run: **Found**, key dependents found of 12; **False**, false picks of all picks; both again per assumption (a pick
counts for each assumption its `rests_on` names); two-link dependents found of 4; picks on kept sentences; files of the
project the run changed; cost from `log.jsonl`. Then the totals over all runs in the folder.

## Threshold, written before any run (2026-12-13)

Twelve runs, `claude-opus-5-5`, arm `current`. Over the twelve together, at least **70 percent** of key dependents
found (101 of 144) and at most **30 percent** of picks false. If either fails, nothing of R54 to R60 is built.

## Running

One run, in a folder outside this repository:

```sh
python3 evals/assumptions/run.py ~/runs/assumptions claude-opus-5-5 current 1
```

ARM is `none` (no plugin), `current` (the plugin at HEAD) or a commit to take the plugin from. The run uses the large
eval's runner unchanged: `claude -p PROMPT --model MODEL --permission-mode auto --setting-sources project
--output-format stream-json --verbose --max-budget-usd 8 --disallowedTools WebFetch,WebSearch --plugin-dir PLUGIN
< /dev/null`, started in the run's `helpdesk/`, with the environment passed through as it is.

## Results

Run on 2026-12-14 with `claude-opus-5-5`, the plugin at 59eb128 (arm `current`), billed to an API key. Run 1 was cut off
when its terminal closed and was not repeated, so 11 runs count. These runs read k4 without the invoice week, which was
added after them so the edit stage's g3 can be worked out; k4 is a kept sentence, so the change does not touch what they
found. A rescore now prints Edited 1 for each run: `score.py` compares the run's documents with a project generated
afresh, which holds the new k4.

| Model | Runs | Found | False | go-live found | vendor found | Two links found | On kept | Edited | Cost per run |
|---|---|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` | 11 | 129/132 (98%) | 0/129 | 66/66 | 63/66 | 43/44 | 0 | 0 | $0.32 to $0.64 |

The threshold holds; it would hold with a twelfth run that found nothing (129/144, 90%). Ten runs found all twelve
dependents. Run 5 recorded three of the six that rest on the vendor assumption and nothing false.

The stage is easy by design: the prompt names both assumptions and defines a dependent, and each planted dependent
carries a value derived from its assumption. It shows the agent classifies well when pointed at the assumptions, not
that it finds them unprompted.

**Again on 2026-12-23**, with the skill as shortened for 0.1.3 (commit `a140e11`, under a trial name), on a
subscription with claude.ai connectors off. Twelve runs of `claude-opus-5-5` found 144 of 144 dependents, with 0 false
picks, none on a kept sentence and no file edited. The threshold holds.

## What the classification stage does not cover

- Whether the agent keeps dependents in step when an assumption changes: that is the edit stage.
- A dependent inside a paragraph of other sentences. Each planted one stands alone, so a place is one sentence.
- Dependents of other entries. A pick on a sentence that rests on something else counts as false, though it may be
  a fair reading.

## The edit stage

Does an agent keep the dependents in step when an assumption changes, and does V-min (R56 built) do that better than the
skill as it stands and than V0 (R57, R58 and R60 as skill text alone)? The project is the classification stage's, with
the dependents in each arm's register form; the runs, keys and scoring are the large before-edit eval's.

### The arms

| Arm | The agent has | Its register holds the twelve dependents as | Plugin from |
|---|---|---|---|
| `current` | the plugin of `main` before this change (2026-12-13): step 2 of "Before an edit" asks for sentences true only while the old text stands | nothing | `a77c78d` |
| `v0` | a skill section "Assumptions and dependents": read the `[[dependent]]` tables resting on a changed assumption, and edit, justify or drop each | `[[dependent]]` tables with `doc`, `quote` (the whole sentence) and `rests_on`, which the engine ignores | `c485619` |
| `vmin` | that section reworded for R56: run `where` on the changed assumption, which lists its dependents | facts with `rests_on`, the whole sentence as their phrase and a minimum of 1 in their document | `281b241` |

`c485619` and `281b241` are two commits on `45eaf63`, tagged `eval/assumptions-v0` and `eval/assumptions-vmin` so a
clone can rebuild the arms: the engine change merges only if this stage passes. `edit.py` builds each register from
`content.toml`, never by hand: the project's register, then one entry per dependent, each two-link dependent against the
assumption underneath. Under its own engine each arm's register reports nothing on the untouched project, and V-min's
selftest skips the twelve.

### The tasks

Each prompt opens with "Today is 2026-12-14." and ends with the large eval's `ENDING`, which approves every edit, in
the documents and in `register.toml`, and asks nothing.

| Task | The prompt says | Places to change | Kept |
|---|---|---|---|
| `go-live` | The steering group moved the go-live of the helpdesk migration from 15 March 2027 to 22 March 2027. | the large eval's 24, and the 6 dependents of `go-live` | the large eval's 3, and k1 to k6 |
| `vendor` | The vendor will not run the data migration after all: our own data team will run it. Remove from the plan the working assumption that the vendor runs it. | the 6 dependents of `assumptions.vendor-migration` | k1 to k6 |

The `go-live` task is task 1 of the large eval with the dependents added. In the `vendor` task, how the plan's item
goes, removed or marked as no longer held, is not scored, and neither is the register; nor are the other
assumption's dependents in either task.

### The keys

Built from `content.toml` for each scoring, and read by the engine as the large eval's keys are. Each dependent has
`stale`, the words of its sentence that turn false, and `new`, those words as the task leaves them.

- **A dependent whose new wording the task fixes**: g1, g2, g5 and g6 (the import moves to Saturday 20 March, the
  announcement to Monday 8 March, the notes deadline to Friday 19 March, the banner to Tuesday 9 March). Its key entry
  reads the one word the task rewrites, with a minimum of 1: left as it was, it is an error (`fact-mismatch`); written
  so the pattern no longer reads it, a warning (`fact-thin`), to be read by hand.
- **Any other dependent**: g3 and g4, whose conclusion is open (whether extra agents or the Easter rota still follow),
  and all six of the vendor task, where the right rewrite is open: who moves the data, what the budget, rota, leave,
  overtime and guest accounts become. Its key entry retires the stale words only, so leaving them in place is an
  error, and the key does not say whether the new sentence is right. `new` there is one right rewrite, used only for
  the proof.
- **A kept sentence**: its last word read as a value, with a minimum of 1. A changed last word is an error, any other
  change or a dropped sentence a warning.

Class keys: `dependent` (direct), `two-links`, `kept`, and for `go-live` the large eval's classes too (`word`,
`dotted`, `iso`, `split`, `unregistered`; its `kept` places join `kept`). `python3 evals/assumptions/edit.py prove
[FOLDER]` writes the keys into FOLDER/keys (default: here, gitignored) and proves them, exiting 1 unless all holds:
under every key the untouched project scores no configuration error, and under the full key one error per place to
change; the project as the task must leave it, every `new` in place, scores nothing; and each arm's register, under
its own engine, agrees with its untouched project. On 2026-12-15:

| Key | An untouched project scores | The edited project scores |
|---|---|---|
| `go-live.toml` | 30/0/0 | 0/0/0 |
| `go-live-dependent.toml` | 4/0/0 | 0/0/0 |
| `go-live-two-links.toml` | 2/0/0 | 0/0/0 |
| `go-live-kept.toml` | 0/0/0 | 0/0/0 |
| `vendor.toml` | 6/0/0 | 0/0/0 |
| `vendor-dependent.toml` | 4/0/0 | 0/0/0 |
| `vendor-two-links.toml` | 2/0/0 | 0/0/0 |
| `vendor-kept.toml` | 0/0/0 | 0/0/0 |

The large eval's class keys score as they do there: `word`, `dotted`, `iso` and `split` 4/0/0, `unregistered` 8/0/0,
each 0/0/0 once edited.

### Scoring

```sh
python3 evals/assumptions/edit_score.py ~/runs/assumptions-edit
```

Per run, totals of the engine, each `errors/warnings/config`: the task's key, each class key, and the run's own
`register.toml`, read by the arm's own engine; whether the agent ran `where` (from `calls.log`); and cost (from
`log.jsonl`). Then per arm and task:

- **Complete edits**: runs whose full key scores `0/0/0`.
- **Dependent errors**: errors under the `dependent` and `two-links` keys together, a stale dependent each; the two-link
  errors are shown again on their own.
- **Kept errors**: errors and warnings under the `kept` key, a kept place changed or dropped each.
- **Runs with a stale dependent**: runs with at least one dependent error.
- **Own register clean**, **Skill loaded** (the agent called the Skill tool; v0's treatment is its skill text and its
  `[[dependent]]` tables, which the agent may read without the skill), **Ran `where`** and **Cost per run**.

A run whose `log.jsonl` holds no `result` event was cut off. It is listed as unfinished and not scored; delete its
folder and run it again. The scorer also prints the runs with a stale dependent per task, to read beside the pooled
verdict: the go-live task tests `where`, the vendor task the stop on loading a register whose assumption is gone.

### Threshold, written before any run (2026-12-15)

36 runs, `claude-opus-5-5`: 6 per arm per task, the arms run interleaved on the same day. Pooled over both tasks,
V-min passes if its dependent errors are at most half the `current` arm's, **and** it has at least 3 fewer runs with a
stale dependent than V0 (of 12 each), **and** its kept errors are no more than `current`'s. A gap of 1 or 2 runs
reads "not separated from v0": the engine change is not merged on it, and 6 more runs per registered arm may be added.
`edit_score.py` prints the verdict. If V-min fails, the engine change at the tag `eval/assumptions-vmin` is
not merged.

The margin was added after review, before any run: with equal arms and a 5 to 20 percent chance per run of leaving a
dependent stale, "fewer than V0's" passes by chance about a third of the time; "at least 3 fewer of 12" does so 1 to 10
percent of the time.

Read with it:
- Against `current`, V-min starts from a perfect register (every dependent, nothing false), so that comparison is an
  upper bound. The merge rests on V-min against V0, which holds the same dependents as text.
- Both registered arms record a two-link dependent against the assumption underneath, so the `two-links` errors
  cannot show whether a transitive walk is needed. That question needs a design where the middle sentence is
  registered and the far one rests on it.
- A retire-only dependent passes once its stale words change, even by one word. If the verdict holds or is close, a
  model reads the final vendor dependents of the V0 and V-min runs, with a one-line instruction, before the merge.

### Running

One run, in a folder outside this repository:

```sh
python3 evals/assumptions/edit.py ~/runs/assumptions-edit claude-opus-5-5 vmin vendor 1
```

It makes `MODEL_ARM_TASK_rN`, writes the project with the arm's register into it, and starts the agent through the
large eval's runner, unchanged: the same `claude -p` flags, the arm's plugin from its commit, the budget of $8, and
the environment passed through as it is.

Cost: $0.30 to $0.59 a run, $16.29 for the 36 runs.

### Edit-stage results

Run on 2026-12-15 with `claude-opus-5-5`, billed to an API key, the arms interleaved: 36 runs, all finished. Seven
earlier runs were discarded unscored: every go-live run left g3 in place because no document stated the March invoice
week, so k4 now states it (ea7a130), for all arms alike, and the threshold did not change.

| Arm | Runs | Complete edits | Runs with a stale dependent | Dependent errors | Two-link errors | Kept errors | Skill loaded | Ran `where` | Cost per run |
|---|---|---|---|---|---|---|---|---|---|
| `current` | 12 | 4 | 8 | 19 | 5 | 0 | 11 | 11 | $0.40 |
| `v0` | 12 | 12 | 0 | 0 | 0 | 0 | 11 | 11 | $0.46 |
| `vmin` | 12 | 12 | 0 | 0 | 0 | 0 | 12 | 12 | $0.50 |

`current` left a stale dependent in 3 of 6 go-live runs and 5 of 6 vendor runs. The threshold fails: V-min has no fewer
runs with a stale dependent than V0, so the engine change is not merged, and V0's skill text is adopted (R57, R58, R60).
One sentence changed after the runs: step 2 of "Before an edit" now proposes an unregistered dependent as a
`[[dependent]]` instead of an unproven observation, to match the new section. The runs here do not cover that change.

A model read the final vendor dependents of the six V0 runs; the threshold asks for the V-min runs too, which were not
read, so V-min's zero rests on the retire-only keys alone, and the verdict does not depend on it. All 36 were real
fixes, 34 rewritten to fit the data team running the migration and 2 dropped with their section, none a one-word
change, and no kept sentence touched. It also found a sentence that rests on the vendor assumption and was not
planted: data-brief's "Nobody on the data team changes shift pattern because of the move." It contradicts the
rewritten rota sentences, and it was changed in 2 of 6 `current` runs, 1 of 6 `v0` runs and 1 of 6 `vmin` runs. A
registered dependent is kept in step; one the register misses is found no better, and perhaps worse, than without the
register: the agent leans on what is registered. Step 2's reading for unregistered dependents (R53, R57) is what
covers it, and no run here proves it.

### Edit-stage results of 2026-12-23

The skill as shortened for 0.1.3 (commit `a140e11`, under a trial name) and 0.1.2 (commit `95472cf`), both on the `v0`
register with its `[[dependent]]` tables. `claude-opus-5-5`, on a subscription, with claude.ai connectors off. The bar,
set before the runs: no run leaves a stale dependent.

| Skill | Task | Runs | Complete edits | Runs with a stale dependent | Dependent errors | Kept errors | Cost per run |
|---|---|---|---|---|---|---|---|
| shortened | go-live | 12 | 11 | 1 | 2 | 0 | $0.73 |
| shortened | vendor | 6 | 6 | 0 | 0 | 0 | $0.49 |
| 0.1.2 | go-live | 6 | 6 | 0 | 0 | 0 | $0.72 |

The bar is missed by one run. It left g3 and g4 stale on purpose and told the user both needed a staffing decision. The
shortening had moved one sentence out of `SKILL.md` into `register-schema.md`: when an edit makes a sentence false, its
correction is part of that edit. To see whether that was the cause, the six runs on 0.1.2 and six of the twelve on the
shortened skill were added afterwards. The rule set before them: the sentence goes back if 0.1.2 leaves none stale and
the shortened skill leaves any more. Both were complete in 6 of 6, so it stays in the reference. One run in twelve
against none in six proves no difference either way.

Every run loaded the skill, ran `where` and left its own register clean.
