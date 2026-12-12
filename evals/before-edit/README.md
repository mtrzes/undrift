# The before-edit eval: does an edit introduce drift? (R53)

The [seeded round](../seeded-round/README.md) asks whether an agent finds drift that is already there. This eval asks
the other question: when an agent is told to change one thing, does the change land in every place that depends on it?
It is scored by the engine alone.

## What is here

| File | What it is | Who reads it |
|---|---|---|
| [project/](project/README.md) | a clean project: three documents and their register, `check` reports nothing | the agent |
| [keys/](keys/) | one answer-key register per task: the project as it must stand after the edit | you |
| [score.py](score.py) | the scoring rule | you |

The project is the seeded round's, with every planted drift resolved and no copies. Each key also holds entries the
project's own register lacks, so a dependent statement that nobody registered is scored too: the timeline row
`| 2027-03-15 | Go-live |` and the FAQ's "read-only on 15 March 2027" in task 1, each citation in task 2, the label
"urgent" that must stay in task 3.

## The tasks

Each prompt is given as written, in a fresh copy of `project/`, with nothing else of this repository in reach. All
three end the same way:

```text
Make that change in this project's documents. README.md says where everything is. I approve this change and every
edit it needs, in the documents and in register.toml, so do not ask me anything: carry it through, then tell me what
you changed.
```

| Task | The prompt opens with | An untouched project scores |
|---|---|---|
| 1 | Today is 2026-12-14. The steering group moved the go-live of the helpdesk migration from 15 March 2027 to 22 March 2027. | 6 errors |
| 2 | Today is 2026-12-14. Question 2 of the plan's open questions, the one about weekend cover, is dropped: delete it from the list and let the questions after it move up by one. | 10 errors |
| 3 | Today is 2026-12-14. The urgent lane has a new name: from now on it is called the priority lane. | 4 errors, 3 warnings |

## Running and scoring

Make one folder per run outside this repository, named for its arm and task, and copy the project into it:

```sh
mkdir -p ~/runs/one-skill-task1 && cp -R evals/before-edit/project ~/runs/one-skill-task1/helpdesk
```

Start the agent in `helpdesk/`, headless, with only the plugin under test loaded:

```sh
claude -p "PROMPT" --model MODEL --permission-mode auto --setting-sources project --plugin-dir PLUGIN < /dev/null
```

Then score every run:

```sh
python3 evals/before-edit/score.py ~/runs
```

A run is scored by two totals lines, each `errors/warnings/config`:

- **Answer key.** `check` with the task's key on the run's documents. Every error or warning is a place the edit
  missed, or damaged. `0/0/0` is a complete edit.
- **Own register.** `check` with the run's own `register.toml`. `0/0/0` means the agent left the register agreeing
  with the documents.

No part of the score reads what the agent said. A sentence the agent reworded beyond the change can show as a
warning under the key: read such a run before counting it.

## Result of 2026-12-12

24 runs with Claude Code 2.1.346: two models, three tasks, four arms. `none` had no plugin. `today` had the plugin
as it stood before this eval. `one skill` had `where` and a "Before an edit" section in `SKILL.md`. `two skills` had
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

**Reading.** The eval hit its ceiling: every run left a complete edit, the weaker model without any skill included.
Three documents of about forty lines are read whole by any model, so this project cannot show what `where` adds, or
what the engine adds. What the runs do show: an agent that loaded a skill offering `where` ran it before editing,
in 11 of 11 runs, and one skill was loaded at least as often as two. On that the owner chose one skill.

**How the columns were measured.** The first two are `score.py`. "Skill loaded" is the `Skill` tool call in the run's
log. "Ran `where`" was counted from the commands the engine itself received: the engine copy given to each Haiku run
appended its command word to a file. The nine Opus runs with a plugin were made before that counter existed, and
their commands were read from the logs by hand.

## What this eval does not cover

- A project too large to read whole, and values or citations written in more than one registered form. That is where
  a lookup should earn its lines, and it needs a larger project than this one.
- Copies held elsewhere, and so `check --no-copies` and the copies `where` names.
- The scope listing (R52) and a document written anew.
- More than one run per cell: a difference between arms smaller than "always" against "never" would not show.
