# The feature loop

How a parent session takes a feature from "tasks approved" to "drift audit
done" without being prompted per task. The steps and commands are the
`sdd-feature` skill's; this file is the method and why.

## Shape
```
parent (holds the feature)
  └─ for each unchecked task, in order:
       pick model → spawn a fresh child → child does ONE task → reports
       parent checks the report → next task, or stop for a decision
```
One child per task, one task at a time; two at once only as "Two children
at once" below allows. Every child starts fresh: context from one task is
never carried into the next. The parent is the only thing that sees the
whole feature.

## Picking the child's model
Decide per task, from the task text, before spawning. See
`agent-delegation.md` for the reasoning.

| Sonnet — straightforward | Opus — complex |
|---|---|
| Files named, change described, verify command exact | Task says "if X turns out costly, stop and decide" |
| Mechanical edit, config, rename, one new test against an existing harness | New scaffolding, first-of-its-kind test, design left open |
| Following a recipe in plan.md | Audits, drift checks, anything reviewing other work |

When unsure, Opus: a wrong answer committed costs more than the model saved.

## What the parent hands the child
A self-contained prompt, the skill's child template filled in: the task
verbatim, its `Read:` list as the file budget, its verify and commit
lines, the tick procedure, findings from earlier tasks that change this
one, open issues in its files, the machine's row, and how to read
(`token-budgets.md` → Other levers). The child should never need the
parent's conversation. It is built whole in a file and read back before
spawning: no placeholder. [9]

Three things go in as they stand, never paraphrased or added to:
- **The project's check commands** (its Checks), each through the
  machine's memory ceiling where it has one (`machines.md`). The parent
  adds no flag of its own. [1]
- **Every check tier the project asks before a tick,** even where the
  task's Verify names fewer: a child runs what its prompt names and no
  more. The full run that counts is the one on the tree committed; the
  child reports both trees and the parent compares them. [2]
- **The rules for long and background runs,** `background-runs.md` →
  Rules, pasted. [3]

## When the parent stops
Only for a decision, never for routine progress:
- a question the spec does not answer
- a red verify whose fix is outside the task
- an outward-facing action not yet approved (push, PR, anything visible)
- a child far over its budget: the task was mis-sized

Before asking, the parent checks what the question rests on, on the screen
or in what feeds it. [10]

Everything else — green verify, a finding already covered by the plan, a
small spec note — the parent records and moves on.

## After each child
The parent checks the child's claims against the repos (commit exists, box
ticked, shas recorded) instead of trusting the report, applies findings
that affect later tasks, and files anything the child noticed outside its
task as an issue (`issue-log.md`).

Three things a report cannot show, which the parent watches:
- **No shell outlives its child.** A child can report done while its
  shell still runs: a wait loop, a test run, a server. After each
  report, before the next child, the parent finds every tool shell started
  since the spawn, on every account, stops the child's, and names them in
  the run report. A search for the task's own commands misses a
  `sleep` loop. [4]
- **A child that is waiting is not stuck.** A message to a subagent that
  waits on its own run can end that run. Message it only when no run of its
  is left and it stayed silent. [5]
- **A child can also stall without a word.** A subagent whose API calls
  fail stops with no notice. A watchdog armed with each spawn
  wakes the parent after a long silence; the parent continues the child
  on its own transcript, never starts over. A check running
  in the child's checkout is not silence. [6]

## After the last task
**One review.** The drift audit holds the code to the spec, so a defect
the spec never imagined passes it: an endpoint that answers anyone, a
secret written to a log, two requests that race. So the parent reviews
what the feature changed, in each product repo, on its feature branch:
`/code-review` at the level the project names (`low` when none, never
`max` or `ultra` unless the owner asks), and `/security-review` when the
plan's **Security review** says yes. A review reads the right diff only
when it is pointed at it (the skill says how). [7]

A finding is sorted like anything a child left: made by this feature, it
is fixed in the feature, by a fix task the parent adds; there before, it
is an issue (`issue-log.md`). A fix task changes only what its ACs state:
behaviour its text adds with no AC has no test. [8] A finding the parent
judges wrong goes in the report with the reason, never silently dropped.

**What to understand.** Each answer the owner gives is only as good as the
owner's grasp of the code, which children write while the parent reads
reports, so nothing else in the loop builds that grasp. The report ends with five
lines:
- the one idea the feature rests on;
- the riskiest change, with repo, file and line;
- how it could fail in use;
- where to look first if it does;
- the lesson that would hold for any project and where it was written, or
  "none" (`learning-loop.md`).

Plain words, every id with its meaning. Not a summary of the tasks: what a
reviewer would want explained before approving the next feature.

## Children on other accounts
Where the owner has more than one account on the machine, a child may run
as a headless session on another, so the feature does not stop when one
account's limit ends. The workflow is the same on every account: the same
prompt, the same one task, the same checks after.

- **Which accounts** is a fact of the machine: the owner says which may be
  used for each run, and the project keeps the list. The parent never
  guesses one or signs in to one. Which has room: `claude-pick --which`
  (`account-label.md`).
- **A headless child cannot ask.** On a decision the spec does not cover
  it stops, changes nothing more and reports. It pushes nothing.
- **Continued, never started over.** A child cut off by its account's
  limit, or stalled, is resumed on its own transcript, or a fresh child
  carries on its uncommitted diff. The work is thrown away only when the
  diff is unusable, and the report says why. Two children never write
  the same task at once.
- **Claude in Chrome** reaches a headless child only with `--chrome`
  (`account-label.md`). A browser served as an MCP server (README →
  Companion tools) does too, one session at a time. A check in the
  owner's real browser is the owner's.
- **Talking to one** (the skill's talk mode): the parent reads what the
  child is doing before it writes, and sends only what changes the
  child's course, never a new task. A message is not an approval: a push,
  a merge, a deploy or an open decision is still the owner's, asked in the
  parent's session and relayed word for word. What the child was told
  goes into the run report.

## Two children at once
One at a time is the rule. Two may run together only when all of this
holds:
- the owner has said parallel runs are wanted, for this run or this
  pair: a yes does not carry over, and a task list that pairs tasks is a
  plan, not the owner's yes;
- the two tasks touch different product repos, never the same one;
- neither needs the result of the other, nor of any task not yet ticked.

Then the spec repo has one writer: at most one running child ticks and
commits there, and every other writes its result to a hand-back file the
parent ticks from. The parent commits by explicit path, never touching a
file a running child may edit. Each child runs its checks one at a time;
two full suites at once is a workstation's ceiling. The parent's report
says which tasks ran together.

## Budget
Each child aims for well under 100k tokens. Going over is allowed when the
task needs it; the child says why. Going far over (roughly 2×) means the
task was too big: stop and report. The parent stays cheap by reading
reports, not files.

Two counts differ by several times: the child's own, what one context
holds, which the budget above is in; and the harness's, the sum of every
turn with cache reads, which the parent sees. The parent reports the
harness's count per task and pauses for size only past a higher line the
project sets.

## Nothing the task did not ask for
The parent adds no guard of its own that costs the owner time or money:
repeated CI runs "in case it is flaky", an extra full build, a review
beyond the one after the last task. If it thinks one is needed, it asks.
The checks a task runs are its Verify line and the repo's Checks
(`verification-harness.md` → CI before a merge).

## Machine limits
The loop runs on someone's workstation, often while they work on it.
Children run verify steps cheapest first and never add a heavy step (a
production build, a watch mode, a dev server) the task does not name.
One the task names runs capped so it cannot take the machine down
(`machines.md`), and clicking through the running app is left to the
person. What a machine allows is its row in `machines.md` → Each machine's
limits; the parent hands every child that row, and on a machine the table
does not list uses the strictest and asks for one. Two loops share a
machine only where their checkouts share nothing a test writes or holds;
what they must share is taken in turn behind a lock the row names.

## Where these rules came from
1. The records app's 006/T1 (16 Dec 2026): the parent wrote `--maxWorkers=4` for a
   script that already passed it; Jest took 20 workers and the laptop hung.
2. FruitFitz 029/T1 ticked without the full tier. The health app's 064/T2 and
   T6a fixed a test after their full run and ticked on it. It came back at
   the records app's 002/T8 with the line in the prompt, so the trees are now compared.
3. Each rule there has its own origin in that file.
4. One child's three wait loops ran for 85 minutes unnoticed.
5. The health app's 064/T5: the parent saw no Maven process between two runs
   and messaged the child; it stopped its second full run, handed back
   uncommitted, and left a loop waiting on a file nothing would write.
6. The records app's 002/T6: a child stopped 13 minutes in and was found 7.5 hours
   later, when the owner said "go on". 002/T8: a resumed child was
   flagged at once, so silence counts from when the watchdog is armed.
   011: three full runs were called stalls.
7. FruitFitz 029/T13: `/security-review` read the main folder's empty
   diff. The records app's 003: it failed on `origin/HEAD` after this file said so.
8. The records app's 001/T15: a fix task's text, not an AC, said a failure notice
   should name "the statuses known by then"; a failed push was reported
   `OK`.
9. FruitFitz 036/T1: the prompt went out with a placeholder where the shared
   rules belonged; they followed by message, once the child had started.
10. FruitFitz 038/T7: the audit read one screen's code and said a row showed
   "Unknown". The owner approved new words for it, and the next child found
   that no such row ever reaches the screen.
