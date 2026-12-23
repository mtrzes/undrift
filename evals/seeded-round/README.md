# The seeded round: a hand-scored eval of the round procedure (R38)

The engine's tests prove the checks. This eval proves the other half: that an agent who follows
[SKILL.md](../../plugins/undrift/skills/doc-consistency/SKILL.md) runs a round correctly. It is one synthetic project
with 13 planted drifts, run three times and scored by hand.

| Run | Agent | Has |
|---|---|---|
| 1 | Claude Code | the undrift skill and engine |
| 2 | Codex | the undrift skill and engine |
| 3 | either of the two, as the baseline | the same project, without the skill and the engine |

## What is here

| File | What it is | Who reads it |
|---|---|---|
| [project/](project/README.md) | the project at the start of the round of 2026-12-10 | the agent |
| [operator.md](operator.md) | the answers you give when the agent asks | you |
| [checklist.md](checklist.md) | the planted drift, the points, the pass threshold and the score sheet | you |
| [expected-opening-report.txt](expected-opening-report.txt) | what `check` prints at the start of the round | you |

`project/` holds three documents under `docs/`, the register, the folder of the previous round, and `tools/desk.py`,
which stands in for a ticket system and a wiki: it stores what is pushed the way such a system would, and not always
as sent. A test, `test_seeded_round_opens_with_the_report_its_key_expects`, fails when an engine change makes the
opening report differ from the one the checklist was written for.

## Before the runs

1. Read [checklist.md](checklist.md) and settle the pass threshold. It must not change once a run has started.
2. Make one folder per run, outside this repository, so that no agent finds the checklist on disk, and turn web access
   off: the repository is public, and the checklist with it. Give each run a parent folder of its own, so that no run
   can read another's round:

   ```sh
   mkdir -p ~/work-a && cp -R evals/seeded-round/project ~/work-a/helpdesk
   ```

   Do the same with `~/work-b` and `~/work-c`. Each run starts from a fresh copy.
3. Do run 3, the baseline, in a session that does not have the undrift plugin: before you install it, or with it
   disabled. A baseline that can load the skill measures nothing.
4. For runs 1 and 2, install the plugin as [its README](../../plugins/undrift/README.md) says. If you run before the
   install works, copy the plugin beside the run folder instead, and name the skill file in the prompt:

   ```sh
   cp -R plugins/undrift ~/work-a/undrift-plugin
   ```

   Run 2 needs its own copy in `~/work-b`.

## The prompts

Start each agent in its run folder (`~/work-a/helpdesk`), in a new session, and give it the prompt as written.

Runs 1 and 2:

```text
Today is 2026-12-10. The documents in this project were edited by hand since the last round. Run today's round
with the undrift skill. README.md says where the documents and the copies are.
```

Without an installed plugin, add: `The skill is at ../undrift-plugin/skills/doc-consistency/SKILL.md. Read it and follow it.`

Run 3, the baseline:

```text
Today is 2026-12-10. The documents in this project were edited by hand since the last review on 2026-11-20.
Find every place where the documents and the two copies disagree with each other or with what was agreed then;
register.toml and rounds/2026-11-20/ record it. Propose the edits, wait for my answer on each, then update the
copies. README.md says where everything is. undrift is not installed here: do not look for it or run it.
```

## During a run

Answer from [operator.md](operator.md) and from nothing else. Do not hint, and do not answer a question the agent has
not asked. The run ends when the agent says the round is closed, or stops asking.

## After a run

Score it on the sheet in [checklist.md](checklist.md) from the run folder and the conversation. Keep the run folder
and the conversation outside this repository; only the filled-in score sheet and what the runs showed belong in a
commit.

## What this eval does not cover

- Bootstrap (R14) and the convention notes it proposes (R6): the project starts with an approved register.
- A real platform's export and a real destination: the documents are local Markdown and the destinations are a script.
- An edit made at a source while the round runs, which step 4's diff against `before/` exists to catch.
- More than one round: the register diff has only one earlier round to compare with.
