# The assumptions eval: can an agent find what rests on an assumption? (R57)

R54 to R56 propose that the agent reads the documents for **dependents**: sentences that are true only while a
registered **assumption** holds as registered, and that do not state it ("Training ends the Friday before go-live").
Before anything of that is built, R57 asks whether a model can find them at all. This is the first stage of that eval,
classification: one agent, on the clean project, is told two assumptions by their register ids and records every
sentence that rests on one of them, directly or through another sentence. The engine places each recorded sentence,
and the places are compared with a hand key. The edit stage, three arms with their own threshold, comes after this
stage passes and is not built yet.

## What is here

| File | What it is |
|---|---|
| [content.toml](content.toml) | what this eval adds to the large before-edit project: a working assumption, its dependents, and sentences to keep |
| [seed.py](seed.py) | lays that over [the large eval's generator](../before-edit-large/generate.py) in memory, and proves project and key |
| [run.py](run.py) | starts one run, through the large eval's runner, with the classification prompt `PROMPT` |
| [score.py](score.py) | the scoring rule |

The large eval's files do not change: its documents and keys stay as they were. `python3 evals/assumptions/seed.py
[FOLDER]` writes `project/` and `keys/` into FOLDER (default: here, both gitignored), runs the large eval's proofs on
the layered project (its register reports nothing, and each of its task keys still scores as before), then proves the
hand key: the engine finds each planted sentence in exactly one place, in its own document, and no two share a place.
It prints the key and exits 1 unless every proof holds.

## The project

The large eval's forty documents, 3,555 lines with this layer. The plan gets a section "Working assumptions" with one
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
| k4 | billing-faq:56 | kept | | The March invoice run follows the usual calendar and does not move for the migration. |
| k5 | partners-brief:48 | kept | | The vendor's support contract is renewed every April on the same terms. |
| k6 | quality-runbook:33 | kept | | After go-live, reply sampling uses the same checklist as before. |

The places are those `seed.py` prints; the scorer builds them afresh from `content.toml` for each scoring. Every
dependent turns false if the go-live moves a week or the vendor does not run the migration, so the edit stage can
retire its wording. That is the test the prompt gives the agent too: a step timed from the switch that simply moves
with it ("Two weeks before: check that every agent can sign in"), of which the large eval's runbooks hold many, does
not turn false, and is not a dependent here. A sentence that writes the go-live date in any form states the
assumption, so the large eval's go-live places are not dependents either.

## The prompt

`PROMPT` in [run.py](run.py), fixed. It names `go-live` with its value and `assumptions.vendor-migration` with its
state, asks for every sentence in `docs/` that rests on one of them, directly or through another sentence, and does
not state it, and asks for `dependents.toml`: one `[[dependent]]` per sentence, with `doc` (the alias), `quote` (an
exact substring of the sentence, at least six words, found nowhere else) and `rests_on` (register ids). It approves
writing that file, asks nothing, and forbids editing a document or the register.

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
found (101 of 144) and at most **30 percent** of picks false. If either fails, nothing of R54 to R56 is built.

## Running

One run, in a folder outside this repository:

```sh
python3 evals/assumptions/run.py ~/runs/assumptions claude-opus-5-5 current 1
```

ARM is `none` (no plugin), `current` (the plugin at HEAD) or a commit to take the plugin from. The run uses the large
eval's runner unchanged: `claude -p PROMPT --model MODEL --permission-mode auto --setting-sources project
--output-format stream-json --verbose --max-budget-usd 8 --plugin-dir PLUGIN < /dev/null`, started in the run's
`helpdesk/`, with the environment passed through as it is.

Cost: not yet measured. The large eval's Opus runs cost $0.49 to $0.72 and read part of the project; this stage reads
all of it, so expect about $1 to $3 per Opus run, and at most $8, the budget cap.

## Results

Run on 2026-12-14 with `claude-opus-5-5`, the plugin at bb61c3f (arm `current`), billed to an API key. Run 1 was cut
off when its terminal closed and was not repeated, so 11 runs count.

| Model | Runs | Found | False | go-live found | vendor found | Two links found | On kept | Edited | Cost per run |
|---|---|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` | 11 | 129/132 (98%) | 0/129 | 66/66 | 63/66 | 43/44 | 0 | 0 | $0.32 to $0.64 |

The threshold holds; it would hold with a twelfth run that found nothing (129/144, 90%). Ten runs found all twelve
dependents. Run 5 recorded three of the six that rest on the vendor assumption and nothing false.

The stage is easy by design: the prompt names both assumptions and defines a dependent, and each planted dependent
carries a value derived from its assumption. It shows the agent classifies well when pointed at the assumptions, not
that it finds them unprompted.

## What this stage does not cover

- Whether the agent keeps dependents in step when an assumption changes: that is the edit stage.
- A dependent inside a paragraph of other sentences. Each planted one stands alone, so a place is one sentence.
- Dependents of other entries. A pick on a sentence that rests on something else counts as false, though it may be
  a fair reading.
