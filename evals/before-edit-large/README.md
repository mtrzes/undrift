# The large before-edit eval: an edit in a project too large to read whole (R53)

The [before-edit eval](../before-edit/README.md) hit its ceiling: three documents of forty lines are read whole by any
model, so every run left a complete edit. This eval asks the same question, does a change land in every place that
depends on it, in a project of forty documents, where the places are written in several spellings and some are split
across a line break. It is scored by the engine alone.

## What is here

| File | What it is | Who reads it |
|---|---|---|
| [content.toml](content.toml) | the text of the project, and every place a task must change or keep | you |
| [generate.py](generate.py) | lays the text out as `project/` and `keys/`, then proves the keys with the engine | you |
| [project/](project/README.md) | the clean project: forty documents and their register, `check` reports nothing | the agent |
| [keys/](keys/) | per task one full key and one key per class of place | you |
| [run.py](run.py) | starts one run: a copy of the project, the arm's plugin, the agent headless | you |
| [score.py](score.py) | the scoring rule | you |

`project/` and `keys/` are generated and committed. Change `content.toml`, then run
`python3 evals/before-edit-large/generate.py`: it rewrites both and exits 1 unless the project agrees with its own
register and, under every key, the untouched project scores only errors and the project as the task must leave it
scores nothing.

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

The register reads the three date spellings under one `{date}` pattern, and the two citation spellings under two
reference patterns bound to one list. A plain text search for one spelling misses the others, and misses every
`split` place; the engine reads them all.

## The tasks

Each prompt opens with "Today is 2026-12-14." and ends as in the first eval:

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
| `check` | the plugin before `where`: `check`, `render`, `selftest`, and a skill with no "Before an edit" section | commit `ccdb179` |
| `where` | the plugin with `where` and the "Before an edit" section | commit `c11b8e2` |

## Running and scoring

One run, in a folder outside this repository:

```sh
python3 evals/before-edit-large/run.py ~/runs/large claude-haiku-5-5 where 2 1
```

That is the first eval's command with a log kept:
`claude -p PROMPT --model MODEL --permission-mode auto --setting-sources project --output-format stream-json --verbose
--max-budget-usd 8 --plugin-dir PLUGIN < /dev/null`, started in the copy of the project. A run that reaches the
budget stops where it is and is scored as it stands. Then score every run:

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

36 runs with Claude Code 2.1.346: two models, three tasks, three arms, two runs per cell, so six runs per row.

| Model | Arm | Complete edits | Own register clean | Skill loaded | Ran `where` | Ran `check` | Cost per run |
|---|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | none | 5 of 6 | 6 of 6 | n/a | n/a | n/a | $0.02 |
| `claude-haiku-5-5` | check | 5 of 6 | 6 of 6 | 5 of 6 | n/a | 5 of 6 | $0.02 |
| `claude-haiku-5-5` | where | 3 of 6 | 6 of 6 | 5 of 6 | 5 of 6 | 5 of 6 | $0.03 |
| `claude-opus-5-5` | none | 6 of 6 | 6 of 6 | n/a | n/a | n/a | $0.49 |
| `claude-opus-5-5` | check | 5 of 6 | 6 of 6 | 6 of 6 | n/a | 6 of 6 | $0.64 |
| `claude-opus-5-5` | where | 5 of 6 | 6 of 6 | 6 of 6 | 6 of 6 | 6 of 6 | $0.65 |

Tasks 1 and 3 hit the ceiling again: 23 of 24 runs complete, and no run missed a place. The one incomplete run, Haiku
with `where` on task 3, changed the three `kept` places: it renamed the flag "urgent" along with the lane, and said
so as a judgement call. All the other misses are in task 2, here as errors under each key:

| Task 2 run | Key | `word` | `q` | `split` | `unregistered` | `kept` | `list` |
|---|---|---|---|---|---|---|---|
| Haiku, none, 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Haiku, none, 2 | 2 | 0 | 0 | 0 | 2 | 0 | 0 |
| Haiku, check, 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Haiku, check, 2 | 8 | 0 | 0 | 4 | 4 | 0 | 0 |
| Haiku, where, 1 | 5 | 0 | 0 | 0 | 5 | 0 | 0 |
| Haiku, where, 2 | 2 | 0 | 0 | 0 | 2 | 0 | 0 |
| Opus, none, 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Opus, none, 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Opus, check, 1 | 2 | 0 | 0 | 0 | 2 | 0 | 0 |
| Opus, check, 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Opus, where, 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Opus, where, 2 | 2 | 0 | 0 | 0 | 2 | 0 | 0 |

No run scored a warning or a configuration error under any key, and every run left its own register clean.

**Reading.** The arms did not separate, and both predictions fail or stay open.

- *An agent without the engine misses the spellings its search does not match.* Not on this project. The twelve
  runs with no plugin missed no registered place in any spelling, and no `split` place. Their logs show searches
  for every spelling or for the bare word (`question`, `March`, `urgent`), most with the line after each hit
  printed. Their one miss is the unregistered "Qs 4 and 5", which runs with the engine missed more often.
- *On the renumbering, an agent with `check` alone misses citations that `where` lists.* It happened once in four
  runs. Haiku with `check` searched one line at a time, missed all four `split` citations, and ended on a clean
  `check`: after a renumbering a stale citation lands on another item that exists, so `check` has nothing to report.
  No run with `where` missed a citation the register reads (64 of 64 in four runs), and one of them said its own
  search had missed the wrapped ones until `where` listed them. But the four runs with no plugin missed none either,
  so one run against none is not a difference between arms.
- *What nobody predicted.* A place the register does not read was missed more often with the engine than without
  it: 2 of 20 with no plugin, 6 of 20 with `check`, 9 of 20 with `where`. One Haiku run with `where` rewrote exactly
  the sixteen citations `where` listed and searched no further, against step 2 of "Before an edit". With two runs
  per cell this is a lead and no more.
- An agent that loaded a skill offering `where` ran it, in 11 of 11 runs. The plugin cost about a third more per
  Opus run, with or without `where`.

So this eval does not show that `where` earns its lines, and does not show the opposite. With no plugin, both models
found every spelling and every line split in forty documents by text search. The one result that speaks for `where`
is the Haiku run with `check` that missed four line-split citations `where` would have listed. Against it stand the
places no pattern reads: there `where` cannot help, and it may let the agent stop early.

**How this was measured.** The tables are `score.py` on the run folders. The sentences about what a run searched for
and said come from reading the logs of the three Haiku runs with five or more errors or with `kept` errors, and are
not part of the score. In every task 2 run the plan's list was renumbered 1 to 9 in the text, checked by looking.
No run without a plugin ran an engine: eleven of the twelve looked for an `undrift` command and found none. That, and
how they searched, was read from the commands in their logs. Three pilot runs made before the matrix (Haiku, task 2,
one per arm) are not counted: each missed "Qs 4 and 5" and nothing else.

## What this eval does not cover

- A sentence that is true only while the old value stands and does not state it ("one week after training ends").
  No key can read it, so no such sentence is in the project.
- A citation of the question that is deleted. Nothing cites question 3.
- The numbers written in the plan's list. The engine counts an ordered item by its position, so a list left as
  `1. 2. 4. 5.` after the deletion scores like one renumbered `1. 2. 3. 4.`: look at the plan of each task 2 run.
- Copies held elsewhere, the scope listing (R52) and a document written anew, as in the first eval.
- A project of real documents. The filler here repeats from team to team, and every place is one sentence at the end
  of a paragraph.
