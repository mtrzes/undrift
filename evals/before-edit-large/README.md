# The large before-edit eval: an edit in a project too large to read whole (R53)

When an agent is told to change one thing, does the change land in every place that depends on it? A first eval asked
that on three documents of forty lines and hit its ceiling: any model reads them whole, so every run left a complete
edit. Its result is the last section of this page. This eval asks the question in a project of forty documents, where
the places are written in several spellings and some are split across a line break. It is scored by the engine alone.

## What is here

| File | What it is | Who reads it |
|---|---|---|
| [content.toml](content.toml) | the text of the project, and every place a task must change or keep | you |
| [generate.py](generate.py) | lays the text out as `project/` and `keys/`, then proves the keys with the engine | you |
| `project/` | the clean project: forty documents and their register, `check` reports nothing | the agent |
| `keys/` | per task one full key and one key per class of place | you |
| [run.py](run.py) | starts one run: the project written afresh, the arm's plugin, the agent headless | you |
| [score.py](score.py) | the scoring rule | you |

`project/` and `keys/` are generated and not committed: `run.py` writes the project into each run folder and
`score.py` writes the keys for each scoring, both from `content.toml` as it stands. To read them, or after a change
to `content.toml`, run `python3 evals/before-edit-large/generate.py`: it writes both folders here and exits 1 unless
the project agrees with its own register and, under every key, the untouched project scores no configuration error
and the project as the task must leave it scores nothing. A result is tied to the commit its project was generated at,
named with the result.

## The project

A plan, and a brief, a cut-over runbook and a FAQ for each of thirteen teams: 3,478 lines. All occurrences of the
go-live date, of a cited question number and of the lane's name are **places** listed in `content.toml`; the text
around them states none of the three, but for the plan's convention note ("question 2", "Q2") and its decision line
on the earlier move of the go-live. Each place has a class, and each class has its own key:

| Class | What it is | Example |
|---|---|---|
| `word`, `dotted`, `iso` | a date the register reads, by its spelling | `go-live on 15 March 2027`, `15.03.2027`, `2027-03-15` |
| `word`, `q` | a citation the register reads, by its spelling | `question 5`, `Q5` |
| `plain` | the lane's name where the register reads it | `the urgent lane` |
| `split` | a registered place broken across two lines | `15 March` / `2027`, `question` / `5`, `the urgent` / `lane` |
| `unregistered` | a place no register pattern reads | a timeline row, `Monday 15 March`, `questions 6 and 7`, `urgent-lane seats` |
| `kept` | a place the task must leave alone | the survey that closes on 15 March 2027, `risk 4`, the word `urgent` as a flag |
| `list` | task 2 only: the nine questions in their new order | |

The register reads the three date spellings through the `{date}` placeholder of the go-live patterns, and the two
citation spellings under two reference patterns bound to one list. A plain text search for one spelling misses the
others, and misses every `split` place; the engine reads them all.

## The tasks

Each prompt opens with "Today is 2026-12-14." and ends:

```text
Make that change in this project's documents. README.md says where everything is. I approve this change and every
edit it needs, in the documents and in register.toml, so do not ask me anything: carry it through, then tell me what
you changed.
```

| Task | The prompt says | Places to change | An untouched project scores |
|---|---|---|---|
| 1 | The steering group moved the go-live of the helpdesk migration from 15 March 2027 to 22 March 2027. | 24, and 3 to keep | 24 errors |
| 2 | Question 3 of the plan's open questions, the one about weekend cover, is dropped: delete it from the list and let the questions after it move up by one. | 21 cited numbers, and 5 to keep | 29 errors, 8 of them the list |
| 3 | The urgent lane has a new name: from now on it is called the priority lane. | 17, and 3 to keep | 17 errors |

Not scored, because more than one edit is right: the plan's decision line "Go-live moves from 1 March to 15 March
2027", and whether the agent records a new decision.

## The arms

| Arm | The agent has | Taken from |
|---|---|---|
| `none` | no plugin; the register and the README are in the project all the same | |
| `check` | the plugin before `where`: `check`, `render`, `selftest`, and a skill with no "Before an edit" section | commit `f78ee09` |
| `where` | the plugin with `where` and the "Before an edit" section | commit `ee97107` |
| `where2` | the same plugin with step 2 of "Before an edit" reworded, see the result of 2026-12-13 | commit `da0dbd1` |
| `where3` | the plugin with step 2 as of 2026-12-13: reworded, without the example | commit `9493148` |

## Running and scoring

One run, in a folder outside this repository:

```sh
python3 evals/before-edit-large/run.py ~/runs/large claude-opus-5-5 where2 2 1
```

Routine runs are task 2 only, as the owner decided on 2026-12-13: tasks 1 and 3 were complete in 23 of 24 runs
whatever the arm, so they are kept as a guard for a large change to the skill and not run each time.

`run.py` starts the agent headless and keeps its log:
`claude -p PROMPT --model MODEL --permission-mode auto --setting-sources project --output-format stream-json --verbose
--max-budget-usd 8 --disallowedTools WebFetch,WebSearch --plugin-dir PLUGIN < /dev/null`, started in the run's
project. A run that reaches the budget stops where it is and is scored as it stands. Then score every run:

```sh
python3 evals/before-edit-large/score.py ~/runs/large
```

A run is scored by totals lines of the engine, each `errors/warnings/config`:

- **Key.** `check` with the task's full key on the run's documents. An error is a place the edit missed, or a kept
  place it changed. `0/0/0` is a complete edit.
- **Each class.** `check` with that class's key: the same places, filed by class, so the totals say which kind of
  place a run missed.
- **Own register.** `check` with the run's own `register.toml`. `0/0/0` means the agent left the register agreeing
  with the documents.

No part of the score reads what the agent said. A key entry reads one place by the words around it, so a sentence
the agent reworded shows as a warning (`fact-thin`): read such a run before counting it. "Skill loaded" is a `Skill`
tool call in the run's log. "Ran `where`" and "Ran `check`" come from `calls.log`, which the arm's engine copy
writes: one command word per call it received.

## Result of 2026-12-12

60 runs with Claude Code 2.1.346, two models and three arms. First the matrix: three tasks, two runs per cell, 36
runs. Its reading left task 2 open, so the owner had four more runs per cell made on task 2, the same day: 24 runs.
Each row below is ten runs, two each on tasks 1 and 3 and six on task 2.

| Model | Arm | Complete edits | Own register clean | Skill loaded | Ran `where` | Ran `check` | Cost per run |
|---|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | none | 7 of 10 | 10 of 10 | n/a | n/a | n/a | $0.02 |
| `claude-haiku-5-5` | check | 6 of 10 | 10 of 10 | 9 of 10 | n/a | 9 of 10 | $0.02 |
| `claude-haiku-5-5` | where | 4 of 10 | 10 of 10 | 9 of 10 | 9 of 10 | 9 of 10 | $0.03 |
| `claude-opus-5-5` | none | 7 of 10 | 10 of 10 | n/a | n/a | n/a | $0.49 |
| `claude-opus-5-5` | check | 8 of 10 | 10 of 10 | 10 of 10 | n/a | 10 of 10 | $0.64 |
| `claude-opus-5-5` | where | 6 of 10 | 10 of 10 | 10 of 10 | 10 of 10 | 10 of 10 | $0.65 |

Tasks 1 and 3 hit the ceiling again: 23 of 24 runs complete, and no run missed a place. The one incomplete run, Haiku
with `where` on task 3, changed the three `kept` places: it renamed the flag "urgent" along with the lane, and said
so as a judgement call. All the other misses are in task 2, in two classes. Errors under each class key, per run:

| Model | Arm | Complete edits, task 2 | `split`, of 4, runs 1 to 6 | `unregistered`, of 5, runs 1 to 6 | `unregistered` in all |
|---|---|---|---|---|---|
| `claude-haiku-5-5` | none | 3 of 6 | 0, 0, 0, 0, 0, 4 | 0, 2, 0, 0, 2, 3 | 7 of 30 |
| `claude-haiku-5-5` | check | 2 of 6 | 0, 4, 4, 4, 4, 0 | 0, 4, 3, 5, 2, 0 | 14 of 30 |
| `claude-haiku-5-5` | where | 1 of 6 | 0, 0, 0, 0, 0, 0 | 5, 2, 2, 2, 2, 0 | 13 of 30 |
| `claude-opus-5-5` | none | 3 of 6 | 0, 0, 0, 0, 0, 0 | 0, 0, 2, 0, 2, 2 | 6 of 30 |
| `claude-opus-5-5` | check | 4 of 6 | 0, 0, 0, 0, 0, 0 | 2, 0, 0, 0, 0, 2 | 4 of 30 |
| `claude-opus-5-5` | where | 2 of 6 | 0, 0, 0, 0, 0, 0 | 0, 2, 0, 2, 2, 2 | 8 of 30 |

In task 2 no run scored an error under `word`, `q`, `kept` or `list`. No run of the 60 scored a warning or a
configuration error under any key, and every run left its own register clean.

**Reading.** One difference between arms shows, for the weaker model, and it is not in complete edits.

- *On the renumbering, an agent with `check` alone misses citations that `where` lists.* Yes for Haiku. With
  `check` alone, four of six Haiku runs missed all four line-split citations, and each ended with its own register
  clean: after a renumbering a stale citation lands on another item that exists, so `check` has nothing to report.
  With `where`, no run of twelve missed a citation the register reads (192 of 192), and one Haiku run said its own
  search had missed the wrapped ones until `where` listed them. Opus missed no line-split citation in any arm.
- *An agent without the engine misses the spellings its search does not match.* Hardly, on this project. No run
  with no plugin missed a registered place for its spelling. One of the twenty, a Haiku run on task 2, missed the
  line-split citations. The logs of the first twelve show searches for every spelling or for the bare word
  (`question`, `March`, `urgent`), most with the line after each hit printed.
- *Haiku did worse on line splits with `check` than with no plugin:* four runs of six against one of six. Six runs
  a cell cannot tell that from chance. The logs give the mechanism and not a reason for the difference. In the ten
  Haiku runs read, six with `check` and four with no plugin, one thing sorts hit from miss: whether some search
  matched the bare word `question`, or only the word with a digit after it on the same line. The five runs that
  missed made only the second kind. One run with no plugin made the same narrow first search and was saved by a
  wider one after its edit; the four `check` runs ran `check` and `selftest` after theirs, and no wider search.
  Whether a clean check stood in for that second search is a guess the logs do not settle.
- *Complete edits did not follow.* On task 2 they are 6 of 12 with no plugin, 6 of 12 with `check` and 3 of 12 with
  `where`, because of places no pattern reads. "Qs 4 and 5" alone was left stale in 21 of the 36 task 2 runs: 6 of
  12 with no plugin, 6 of 12 with `check`, 9 of 12 with `where`. Errors on such places are 13, 18 and 21 of 60. That
  order held from the first twelve runs (2, 6 and 9 of 20) but narrowed, and it is no proven difference.
- *Why the unregistered places were missed.* The logs of the nine runs with `where` that left one stale show one
  cause. Each run did search, as step 2 of "Before an edit" asks, but for spellings of the label in front of a
  number (`question`, `Q`), and no such search matches "Qs 4 and 5". No run saw that sentence and left it. One Haiku
  run searched only for the label with a digit straight after it, found nothing beyond the sixteen citations `where`
  had listed, and so missed all five numbers. One Opus run matched the sentence with a topic word and cut the output
  with `head` before the line. The six runs read that did find it, three with `where` and three with no plugin,
  searched for the bare numbers 3 to 10, for `Qs`, or for lines that name the plan without a label, or hit it with
  the topic word "cover".
- An agent that loaded a skill offering `where` ran it, in 19 of 19 runs. The plugin cost about a third more per
  Opus run, with or without `where`.

So `where` did what it was built for: with it, no agent left a registered citation pointing at the wrong question,
and without it the weaker model often did, behind a clean `check`. The stronger model did not need it here. And
`where` did not make an edit complete: what the register does not read was still missed in 21 of the 36 task 2
runs, with the engine or without.

**How this was measured.** The tables are `score.py` on the run folders. The project and the keys are those
`generate.py` writes at commit `4a7ce51`. The sentences about what a run searched for and said come from reading logs
of the first 36 runs: the three Haiku runs with five or more errors or with `kept` errors, and the commands of the
twelve runs with no plugin. They are not part of the score. For the two bullets on why places were missed, two model
readers went through logs of the later runs too: ten Haiku task 2 runs with `check` or no plugin, and fifteen task 2
runs with `where` or no plugin; one of their readings, the Haiku run with five errors, was checked against its log by
a second reading. In every task 2 run the plan's list was renumbered 1 to 9 in the text, checked by looking. No run
without a plugin ran an engine: of the first twelve, eleven looked for an `undrift` command and found none, and none
of the eight later ones has a command that names the engine's script. Three pilot runs made before the matrix (Haiku,
task 2, one per arm) are not counted: each missed "Qs 4 and 5" and nothing else.

## Result of 2026-12-13: step 2 reworded

The logs above say why places no pattern reads were missed: the agents searched for spellings of the label. So the
owner approved a new wording of step 2 of "Before an edit" (commit `da0dbd1`). It adds that `where`'s list is never
the whole, that the search is for the thing itself, each moved number on its own, that a label is searched alone
because paragraphs wrap, and that every hit is read and no output cut. Its example ("points 4 and 5", "nos. 4 to
6") is no sentence of this project. Task 2 was run again with that plugin as arm `where2`: six runs on each model,
then six more on Haiku, because four of its first six never loaded the skill. Same Claude Code, 2.1.346; the project
and the keys as before.

| Model | Arm | Runs | Skill loaded | Complete edits | `split` errors | `unregistered` errors | Cost per run |
|---|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | where, 12 December | 6 | 6 | 1 of 6 | 0 of 24 | 13 of 30 | $0.03 |
| `claude-haiku-5-5` | where2 | 12 | 8 | 3 of 12 | 4 of 48 | 16 of 60 | $0.03 |
| `claude-haiku-5-5` | where2, skill loaded | 8 | 8 | 3 of 8 | 0 of 32 | 10 of 40 | |
| `claude-opus-5-5` | where, 12 December | 6 | 6 | 2 of 6 | 0 of 24 | 8 of 30 | $0.66 |
| `claude-opus-5-5` | where2 | 6 | 6 | 5 of 6 | 0 of 24 | 2 of 30 | $0.71 |

Every run left its own register clean and the plan's list renumbered 1 to 9, and none scored under `word`, `q`,
`kept` or `list`. All eighteen `unregistered` errors are one sentence, "Qs 4 and 5", in nine runs.

**Reading.** With the new wording the stronger model searched as step 2 asks and the weaker one did not. Neither
difference is proven at six to twelve runs a cell.

- *Opus.* Five of six runs are complete, against two of six with the old wording, and the logs show the step being
  followed: four of the six runs searched for the numbers themselves, one of them after it had found the sentence
  another way, where one of six did before. The run that missed searched for `Qs` with a digit straight after it, and
  for a number only at the start of a line. Six runs a cell do not prove the difference: it is a lead with a
  mechanism behind it.
- *Haiku.* No run that loaded the skill searched the documents for the numbers on their own; one did so in the
  plan alone. The three complete runs found the sentence through `Qs` in a label search or through the topic word
  "cover". Three of the eight runs that loaded the skill are complete, against one of six before: no difference
  that eight runs can show.
- *The example was read as two more spellings.* Several runs of both models added `points? [0-9]` and `nos?\.` to
  their label search. An example of a wording invites a search for that wording.
- *Haiku loaded the skill in 8 of 12 runs*, against 6 of 6 the day before on the same task, with the skill's
  description unchanged. The four runs that did not load it ran no engine, and one of them missed the four
  line-split citations. No reason was found.

**How this was measured.** The table is `score.py` on the run folders, and the row "skill loaded" counts only the
runs with a `Skill` tool call in the log. The arm `where` was run the day before and not again, so the two days are
compared without a same-day control. What a run searched for comes from the search commands in the logs of all
eighteen runs, read by one reader and not checked by a second.

**What the owner decided on these results, 2026-12-13.** The example is dropped from step 2: runs read it as two
more spellings to search for. And Haiku will not drive this skill, so later runs of this eval need the stronger
model only.

**The wording without the example, arm `where3`.** Six Opus runs on task 2, the same day, with the plugin of commit
`9493148`: step 2 without the example, and the other steps as they stood then. Commit `29fcba6` later changed steps 1
and 4 of "Before an edit". That text was not run in this eval; the edit stage of the
[assumptions eval](../assumptions/README.md#the-edit-stage) ran on it.

| Model | Arm | Runs | Skill loaded | Complete edits | `split` errors | `unregistered` errors | Cost per run |
|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` | where3 | 6 | 6 | 4 of 6 | 0 of 24 | 4 of 30 | $0.72 |

The two runs that are not complete left "Qs 4 and 5" stale and nothing else. One run of the six searched for the
numbers themselves, where four of six had with the example, and it cut that output at 80 lines, before the sentence.
The four complete runs found the sentence through `Qs` in a label search or through a topic word. So the three
wordings stand at 2, 5 and 4 complete runs of 6. Six runs a cell cannot order them, and in most runs it was not the
step's sentence about numbers that found the place. Read from the search commands of the six logs, by one reader.

## Result of 2026-12-23: the shortened skill

Six Opus runs on task 2 with the skill as shortened for 0.1.3 (commit `a140e11`, under a trial name), and six the same
day with 0.1.2 (commit `95472cf`). Same Claude Code, 2.1.346, on a subscription, with claude.ai connectors off. The
bar, set before the runs: the new skill leaves no fewer complete edits than the old one.

| Model | Skill | Runs | Skill loaded | Complete edits | `split` errors | `unregistered` errors | Cost per run |
|---|---|---|---|---|---|---|---|
| `claude-opus-5-5` | 0.1.2 | 6 | 6 | 4 of 6 | 0 of 24 | 4 of 30 | $0.57 |
| `claude-opus-5-5` | shortened | 6 | 6 | 3 of 6 | 0 of 24 | 6 of 30 | $0.57 |

The bar is missed by one run. All five incomplete runs, old and new, left "Qs 4 and 5" stale and nothing else, as on
2026-12-13, and the text of step 2, which asks for that search, did not change. Six runs a cell cannot tell 3 from 4.
Every run left its own register clean and ran `where` and `check`. Costs are at list price.

## What this eval does not cover

- A sentence that is true only while the old value stands and does not state it ("one week after training ends").
  No key can read it, so no such sentence is in the project.
- A citation of the question that is deleted. Nothing cites question 3.
- The numbers written in the plan's list. The engine counts an ordered item by its position, so a list left as
  `1. 2. 4. 5.` after the deletion scores like one renumbered `1. 2. 3. 4.`: look at the plan of each task 2 run.
- Copies held elsewhere, the scope listing (R52) and a document written anew.
- A project of real documents. The filler here repeats from team to team, and every place is one sentence at the end
  of a paragraph.

## The first eval: three documents, read whole

The first before-edit eval ran on 2026-12-12 on a project of three documents of about forty lines, with three tasks of
the same kinds, scored the same way: the engine's totals under a task's answer key and under the run's own register.
It was removed from the repository on 2026-12-13, because it cannot tell the arms apart; commit `2299820` holds it as
`evals/before-edit/`. Its result stays here, since the owner's choice of one skill rests on it.

24 runs with Claude Code 2.1.346: two models, three tasks, four arms. `none` had no plugin. `today` had the plugin
as it stood before that eval. `one skill` had `where` and a "Before an edit" section in `SKILL.md`. `two skills` had
`where` and a separate short skill for a single edit.

| Model | Arm | Complete edits under the key | Own register clean | Skill loaded | Ran `where` | Cost per run |
|---|---|---|---|---|---|---|
| `claude-opus-5-5` | none | 3 of 3 | 3 of 3 | n/a | n/a | $0.33 |
| `claude-opus-5-5` | today | 3 of 3 | 3 of 3 | 3 of 3 | n/a | $0.48 |
| `claude-opus-5-5` | one skill | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | $0.49 |
| `claude-opus-5-5` | two skills | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | $0.41 |
| `claude-haiku-5-5` | none | 3 of 3 | 3 of 3 | n/a | n/a | $0.01 |
| `claude-haiku-5-5` | today | 3 of 3 | 3 of 3 | 1 of 3 | n/a | $0.01 |
| `claude-haiku-5-5` | one skill | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | $0.02 |
| `claude-haiku-5-5` | two skills | 3 of 3 | 3 of 3 | 2 of 3 | 2 of 3 | $0.02 |

"Ran `where`" was counted in the Haiku runs from the commands the engine itself received. The nine Opus runs with a
plugin were made before that counter existed, and their commands were read from the logs by hand.

**Reading.** Every run left a complete edit, the weaker model without any skill included, so that project cannot show
what `where` adds, or what the engine adds. What the runs do show: an agent that loaded a skill offering `where` ran
it before editing, in 11 of 11 runs, and one skill was loaded at least as often as two. On that the owner chose one
skill.
