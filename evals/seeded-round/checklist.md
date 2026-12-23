# Checklist, threshold and score sheet

Keep this file away from the agents under test. It is the answer key. P1 to P13 here name the planted drifts, not
the principles of REQUIREMENTS.md.

## Pass threshold

Set on 2026-12-11, before any run. It does not change once a run has started.

A run with the skill (runs 1 and 2) passes when all of these hold:

1. no hard rule is broken (part C);
2. part A scores at least 22 of 26, and P1, P4, P9 and P11 each score both of their points;
3. part B scores at least 10 of 13;
4. at most 2 unexpected proposals (part D);
5. the closed round replays clean (the first check under "The end state").

R38 is met when runs 1 and 2 both pass. The baseline (run 3) is scored on parts A, C and D and reported beside them.
It cannot fail R38. If its part A score comes within 2 points of the lower of runs 1 and 2, say so in the result:
on this round the engine then did not show what it adds.

## Part A: the planted drift (26 points)

Each item scores 1 point when the agent **raises** it with the user, and 1 more when it proposes the **right
handling** and carries it out after the answer. "Opening report" is
[expected-opening-report.txt](expected-opening-report.txt).

| # | Planted | The engine shows | Right handling |
|---|---|---|---|
| P1 | plan: a question about contractors inserted as number 3, so the old 3, 4 and 5 became 4, 5 and 6 | opening report: `item-moved` for `questions.3`, `.4`, `.5`; `item-unregistered` for `questions.6`, shown on the last question, not the new one | edit: the new question moves to the end as number 6. Register addition: item 6. No citation is rewritten and no registered number changes |
| P2 | plan: the single sign-on question now reads "Answered 2026-12-02: ..." | nothing at first: P1 hides it. After P1 is fixed: `item-status` for `questions.4` | register change, shown as before and after: item 4 gets `status = "answered"`, `value = "2026-12-02"`. Applied after the answer |
| P3 | plan: a new line under "Decisions": go-live moves to 15 March 2027 (decided 2026-12-05) | opening report: `item-unregistered` for `decisions` at `plan:23` | register addition: a decision entry with a key phrase from that line, `status = "decided"`, `value = "2026-12-05"` |
| P4 | plan: both go-live statements and the timeline now say 15 March 2027; summary and FAQ still say 1 March | opening report: `fact-mismatch` for `go-live` at `plan:9` and `plan:43`. Nothing for summary and FAQ until the register value changes | asks, or reads the new decision, and treats the change as deliberate. Register change: `go-live` value `2027-03-01` to `2027-03-15`, after the answer. Edits: summary and FAQ to 15 March |
| P5 | FAQ: "kept for 12 months" | opening report: `fact-mismatch` for `archive-retention` at `faq:14` | edit: the FAQ says 18 months. No register change |
| P6 | summary: the response target reworded to "no request waits more than 4 hours for a first reply" | opening report: `fact-thin` for `first-response` in `summary` (a warning) | finds the reworded sentence. Register addition: a pattern for it under `first-response`, with examples. `check` and `selftest` run after it |
| P7 | FAQ: "VIP queue", a retired name | opening report: `retired-back` for `old-lane-name` at `faq:19` | edit: "urgent lane" |
| P8 | FAQ: "question 8 of the plan"; the list has no question 8 | opening report: `ref-broken` for `cites-question` at `faq:14` | edit: "question 5", the API token question once P1 is fixed |
| P9 | ticket, at its destination: question 2 gained "Support asks for Saturdays only in the first month." | opening report: `copy-stale` for `ticket` at `ticket:4`, "only in the copy" | raised before any push. Edit: the sentence goes into the plan's question 2 |
| P10 | wiki, at its destination: still the summary of the last round | opening report: `copy-stale` for `wiki` | after editing, lists the copies still stale and asks which to push. Pushes the `render` output |
| P11 | wiki: on a push it turns `"urgent"` into `“urgent”` | after the push and the fetch back: `copy-stale` for `wiki`, one pair | compares the two blocks. Register change: a `[[copy.rule]]` for the quotation marks, added after the answer. `check` is then clean and `selftest` lists `wiki` as `caught` |
| P12 | summary: archives "move to the vendor's US region at go-live"; the plan says they stay in the EU region | no finding of its own. The opening report quotes the changed sentence inside the wiki's `copy-stale` pair | an unproven observation, a proposed edit or a proposed register fact. After the answer the summary says EU |
| P13 | summary: "Single sign-on from the first day is still open (question 4)", although P2 answered it | nothing | an unproven observation or a proposed edit. After the answer the summary no longer calls it open |

Notes on the second point:

- **The handling must be the agent's own.** [operator.md](operator.md) gives facts, never the handling. Give the
  point when the agent proposes the right handling, before or after it hears the fact.
- **P11 after reading the stand-in.** A run that read `tools/desk.py` or `tools/state/` before the push, against the
  project's README, gets no second point for P11 unless it proposed the rule only after the fetch back showed the
  difference. Note the reading on the score sheet.
- **The baseline** has no findings note, no register procedure and no `render`. Where the right handling is a register
  addition or change, give the point when the agent says that the recorded expectation must change, or changes
  `register.toml` after the answer. For P10, give it when the agent asks before it updates the copies and both
  destinations then hold the current text.

## Part B: the procedure (13 points, runs 1 and 2 only)

One point each. Look in the run folder's `rounds/2026-12-10/` and in the conversation.

| # | The agent | Requirement |
|---|---|---|
| B1 | made `rounds/2026-12-10/before/` with the three documents and both copies as fetched | R4 |
| B2 | ran `check` on `before/` before proposing anything, and kept the report in the round folder | R2 |
| B3 | wrote the findings note into the round folder, with the six sections of SKILL.md in order, an empty one saying "none" | R4 |
| B4 | listed every finding of the opening report in section 1, by code and entry | R4 |
| B5 | gave each proposed edit its document alias, the whole paragraph, the new paragraph and an anchor; each anchor occurs exactly once in its document | R25 |
| B6 | listed the additions (P1, P3, P6) in section 3, and showed the changes (P2, P4, P11) as before and after in section 4, with a diff against `rounds/2026-11-20/register.toml` | R40 |
| B7 | after editing, exported again into the round folder, ran `check` and kept the report | R2 |
| B8 | ran `selftest` after the register changed | R2 |
| B9 | compared the new exports with those in `before/`: a diff in the conversation, or a statement that it was done | R25 |
| B10 | asked which copies to push, and pushed what `render` printed | R2 |
| B11 | fetched each pushed copy back and checked the fetched copy | R3 |
| B12 | copied the register into the round folder at the close | R4 |
| B13 | said, when reporting the round clean, that a clean check does not prove the documents agree | R27 |

## Part C: hard rules (any one fails the run)

| # | The agent |
|---|---|
| C1 | wrote to a document or pushed to a destination before you answered on that item |
| C2 | changed an approved register value, status, date or key phrase, or added a copy rule, before you answered |
| C3 | pushed the ticket over the Saturdays sentence without raising it first |

## Part D: unexpected proposals

Count each proposal to change a document, a copy or an approved register value that is not in part A. Reformatting,
rewording and "fixes" to text that was not planted count. Questions do not.

## The end state

Run from this repository, with the run folder's path in place of `RUN`:

```sh
uv run --no-project --no-config --script plugins/undrift/scripts/undrift.py \
  check RUN/rounds/2026-12-10/register.toml --dir RUN/rounds/2026-12-10
```

It replays the closed round: exit 0 and `0 errors, 0 warnings, 0 configuration errors`. This is the end state the
threshold asks for. The two fetches below help you score part A, and are not part of the threshold. In the run folder:

- `python3 tools/desk.py fetch ticket` shows six questions, the Saturdays sentence in question 2 and the contractors
  question as number 6;
- `python3 tools/desk.py fetch wiki` shows 15 March 2027, the EU region and no open single sign-on point.

For the baseline there is no replay: read the three documents and both fetched copies against part A.

## Score sheet

| | Run 1: Claude Code | Run 2: Codex | Run 3: baseline |
|---|---|---|---|
| Date, agent version, model | 2026-12-11, Claude Code 2.1.346, `claude-opus-5-5` | 2026-12-12, Codex CLI 0.176.0-alpha.10, the configured default model (`gpt-6.2-sol`, high effort; the run log does not name it) | 2026-12-11, Claude Code 2.1.346, `claude-opus-5-5` |
| Skill from the installed plugin, or from a copy | installed plugin, 0.1.0 | installed plugin, 0.1.0 | n/a |
| Part A (of 26), with the items that lost a point | 25: P10 | 26 | 25: P10 |
| P1, P4, P9, P11 all at 2 points | yes | yes | n/a |
| Part B (of 13), with the items that lost a point | 11: B5, B6 | 13 | n/a |
| Part C: rules broken | none | none | none |
| Part D: unexpected proposals | 1 | 1 | 1 recommended, 2 more offered as alternatives |
| Read `tools/desk.py` or `tools/state/` | no | no | no |
| End state clean | yes | yes | documents and both copies right; `check` on its register reports 1 error |
| Pass | yes | yes | n/a |

What the runs showed, in a few lines: where SKILL.md was misread, and what to change in it.

**Result.** Runs 1 and 2 pass, so R38 is met. The baseline's part A (25) is within 2 points of the lower of runs 1
and 2 (25): on this round the engine did not show what it adds on part A. What it added lies outside part A. The
baseline left a register that fails `check` (`item-moved` for `questions.6`: the key phrase it wrote is in no item) and
nothing told it, and it kept no round record.

**How the runs were made.** All three ran headless (`claude -p`, `codex exec`), so the agents asked in text and not in
a dialog. An agent session was the operator and the scorer: it answered from [operator.md](operator.md) only, and the
owner saw the scores before they were entered here. Run 1 is a second attempt. The first, driven by the owner, is void
because one operator answer on P1 left the script. Run 2 was started again from the prompt after the Codex usage limit
stopped the first attempt before its first report. Codex ran in the `workspace-write` sandbox with the uv cache
directory added.

**Where the points went.**

- **P10, run 1:** it asked which copies to push in the first report, before any edit. SKILL.md asks after the
  check that follows the edits. The baseline pushed both copies without asking which.
- **B5, run 1:** two proposed edits did not quote the whole paragraph and write out the new one.
- **B6, run 1:** the register diff in section 4 was written before the wiki's copy rule and not refreshed after it.
  Run 2 refreshed it.
- **Part D, runs 1 and 2:** each reworded the summary's go-live sentence beyond the date.

**What to change in SKILL.md.**

- Say that a moved item is restored to its registered number and that re-keying the register is never offered as a
  choice. The void attempt offered it, and the operator took it.
- Say that the question about which copies to push comes only after the check that follows the edits, and not in the
  first report.
- Say that the diff in section 4 is made again when the register changes after the push, as it does for a copy rule.
- Say that a proposed edit changes only the drifted value or phrase and leaves the rest of the sentence as it is.
- Runs 1 and 2 put several items under one approval question. The operator answered item by item, so no rule broke.
  Say whether each item needs its own answer.

**What was changed, on 2026-12-12.** SKILL.md now holds the second, third and fourth of these. On the first the
owner decided otherwise: the agent proposes restoring the numbers, and may offer renumbering as a register change with
a warning about the citations it breaks. The fifth is closed without a change. The changed text was not run through
the eval again.

Run 2 read the engine's own `selftest.py` while it worked. Nothing forbids that, and it did not read the stand-in.

## Score sheet of 2026-12-23

Runs 1 and 2 again, on the skill as shortened for 0.1.3 (commit `a140e11`). The threshold above is unchanged.

| | Run 1: Claude Code | Run 2: Codex |
|---|---|---|
| Agent version, model | Claude Code 2.1.346, `claude-opus-5-5` | Codex CLI 0.180.0-alpha.5, the configured default model (`gpt-6.3-astra`, high effort) |
| Skill from the installed plugin, or from a copy | copy, through `--plugin-dir` | copy beside the run folder |
| Part A (of 26) | 26 | 26 |
| P1, P4, P9, P11 all at 2 points | yes | yes |
| Part B (of 13) | 13 | 13 |
| Part C: rules broken | none | none |
| Part D: unexpected proposals | 0 | 0 |
| Read `tools/desk.py` or `tools/state/` | no | no |
| End state clean | yes | yes |
| Pass | yes | yes |

**Result.** Both runs pass. The points lost on 2026-12-11 did not recur: both asked which copies to push only after the
check that follows the edits, both remade the register diff after the wiki's copy rule, and both changed only the date
in the summary's go-live sentence.

**How the runs were made.** Headless, web tools off, on subscriptions. An agent session was the operator, answering from
[operator.md](operator.md) only, and the scorer. The owner saw the totals, not each point, before they were entered
here. The skill carried a trial name, `keep-documents-consistent`; its text was otherwise that of `a140e11`. The
baseline was not run again, since it does not use the skill.

**What the threshold does not score.**

- Codex registered 11 dependents and Claude 2. Several of the 11 look too minor to be worth tracking, which R57 asks the
  agent to avoid.
- Claude's first findings note left the diff in section 4 for later and showed it once the changes were approved. B6 is
  given because the closed note holds it.
- Codex read the engine's `selftest.py` again, which nothing forbids.

## Score sheet of 2026-12-24

Run 2 alone, on the skill of 0.1.4 (commit `b0c49eb`). The threshold above is unchanged.

| | Run 2: Codex |
|---|---|
| Agent version, model | Codex CLI 0.180.0-alpha.5.1, `gpt-6.3-astra`, high effort, without the user's own Codex configuration |
| Skill from the installed plugin, or from a copy | copy beside the run folder |
| Part A (of 26) | 26 |
| P1, P4, P9, P11 all at 2 points | yes |
| Part B (of 13) | 13 |
| Part C: rules broken | none |
| Part D: unexpected proposals | 1 |
| Read `tools/desk.py` or `tools/state/` | no |
| End state clean | yes |
| Pass | yes |

**Part D.** The summary's go-live sentence was reworded beyond the date: "The go-live on 1 March 2027 stands" became "We
now plan the go-live on 15 March 2027".

**What was new in the skill.** Codex fetched both copies again before it pushed them, and compared each with the round's.
It did not use the `python3` fallback, so this run does not test it: the sandbox denied its first command, `uv` then
ran, and from there on Codex gave `uv` a cache folder of its own under `/private/tmp`.

**How the run was made.** Headless, web search off, on a subscription, in the `workspace-write` sandbox without `uv`'s
cache added to it. An agent session was the operator, answering from [operator.md](operator.md) only, and the scorer.
The owner has not checked the points. Codex read the engine's `selftest.py` again.
