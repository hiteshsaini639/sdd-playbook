# The feature loop

How a parent session takes a feature from "tasks approved" to "drift audit
done" without being prompted per task.

## Shape
```
parent (holds the feature)
  └─ for each unchecked task, in order:
       pick model → spawn a fresh child → child does ONE task → reports
       parent checks the report → next task, or stop for a decision
```
One child per task, one task at a time; two at once only as "Two children
at once" below allows. Every child starts
fresh: context from one task is never carried into the next. The parent is
the only thing that sees the whole feature.

## Picking the child's model
Decide per task, from the task text, before spawning. See
`agent-delegation.md` for the reasoning.

| Sonnet — straightforward | Opus — complex |
|---|---|
| Files named, change described, verify command exact | Task says "if X turns out costly, stop and decide" |
| Mechanical edit, config, rename, one new test against an existing harness | New scaffolding, first-of-its-kind test, design left open |
| Following a recipe in plan.md | Audits, drift checks, anything reviewing other work |

When unsure, Opus. A wrong Sonnet answer that gets committed costs more than
the model saved.

## What the parent hands the child
A self-contained prompt: feature and task id, repo paths and branch, the
task's text verbatim, its `Read:` list as the file budget, its verify and
commit lines, the shas/tick procedure, any findings from earlier tasks that
change this one, the machine limits (below), and how to read: the
governing documents by section and test output by its summary
(`token-budgets.md` → Other levers). The child should never need
to read the parent's conversation.

The check commands in the prompt are the project's own, copied as they
stand (its Checks), each through the machine's memory ceiling where the
machine has one (`machines.md`). The parent adds no flag of its own: at
Healic 006/T1 it wrote `npm test -- --maxWorkers=4` for a script that
already passed `--maxWorkers`, Jest took 20 workers, and the laptop hung.

The prompt also says how to wait: a long command runs in the foreground,
with a generous timeout and its output to a file, never behind a loop over
`pgrep -f` or `pkill -f`, whose pattern matches the loop's own shell, so it
never ends. Before reporting, the child stops every background shell it
started and says so. The skill's child template carries these lines
(CardiRehab 065's review fixes, 2026-12-07: this paragraph said so, the
template did not, and a child handed back with two such loops running).
The template saying so was not enough: on 2026-12-09 CardiRehab 068/T6's
child wrote one again, so the playbook's Bash guard now refuses such a
loop before it runs (`machine-checks.md`).

The prompt names every check tier the project asks for before a tick
(fast, test, full), even when the task's own verify line names fewer: a
child runs what its prompt names and no more (FruitFitz 029/T1 ticked
without the full tier; the parent ran it after). The full run that
counts is one on the tree committed: a fix after it, even one line of a
test, means another full run (CardiRehab 064/T2 and T6a each fixed a
test after their full run and ticked on the earlier run; the parent ran
it after both times; the line is in the skill's child template since
064). It came back at Healic 002/T8 with the line in the prompt, so it
is now a check: the child reports the tree its full run tested and the
tree it committed, and the parent compares them. A test run longer than
the tool's foreground limit runs in the background with its output to a
file, and the child waits on its process id (`kill -0 <pid>`) in short
foreground checks; it never hands back while a run of its own is still
going (029: the full test took about ten minutes, past a 600 s limit, and
two children handed back mid-run, one with its work uncommitted). A
background run names its folder in the command itself (`npm --prefix
backend test > log &`, or `(cd backend && npm test) > log &`): in
`cd backend && npm test &` the `&` takes the `cd` with it, so the next
command runs in the old folder (Healic 003/T3: the NRCES check ran from
the spec repo and failed on a missing `package.json`).
A server started in the background is stopped by its own pid, the one
listening on its port (`ss -ltnp`) or the one its start-up line prints;
`$!` is the pid of the shell or wrapper that launched it, and killing that
leaves the server running (Healic 003/T9: the app ran a minute longer
against the database after `kill $!`).

The prompt also says: when the task's change breaks an older feature's
test that states the old truth (a menu list, a count), the child updates
the expected value to the new truth, and never narrows the assertion
(a `slice`, a dropped item) so it no longer checks the whole thing.
Narrowing turns the test green and blind at once (FruitFitz 018/T10
sliced two menu tests to their first three entries when it added a
menu item; the parent had a later task restore them).

## When the parent stops
Only for a decision, never for routine progress:
- a child reports a question the spec does not answer
- a child's verify is red and the fix is not inside that task
- an outward-facing action the user has not already approved (push, PR,
  anything visible to others)
- a child crosses the budget by a wide margin — the task was mis-sized

Everything else — green verify, a finding already covered by the plan, a
small spec note — the parent records and moves on.

## After each child
The parent checks the child's claims against the repos (commit exists, box
ticked, shas recorded) instead of trusting the report, applies any finding
that affects later tasks, files anything the child noticed outside its task
as an issue (`issue-log.md`), and pushes if the user approved pushing.

When spawning, tell the child about open issues in the files it will touch,
so it neither rediscovers them nor fixes them in passing.

**No shell outlives its child,** on every account a child runs on (a
subagent, or a headless child on another account). A child can report
done while shells it started still run: a wait loop that never ends, a
test run, a server. The parent notes the time before spawning. After the
report, before the next child, it lists every Claude Code tool shell
started since then, from any account (each sources a
`shell-snapshots/snapshot-bash-…` file, so one `ps` finds them all):

    ps -eo pid,etimes,args | awk -v age=$(( $(date +%s) - start )) -v me=$$ \
      '$1 != me && $2 <= age && /shell-snapshots\/snapshot-bash/ && !/awk -v age/'

Every one the parent did not start itself is the child's. The parent
stops it, stops the child too if it still shows as running, and names
both in the run report. Looking only for the task's own commands (`pnpm`,
`flock`) misses a `bash` loop running `sleep`. That is how one child's
three wait loops ran for 85 minutes unnoticed.

**A child that is waiting is not stuck.** When a subagent's notice says
it waits on its own background work, it is still alive: wait for its
next notice, and do not message it to "carry on". A message moves the
call it is waiting in to the background, and the child may take that as
the end and hand back with its run unfinished. Message it only when the
`ps` above shows none of its runs or loops left and it has stayed silent.
Learned at CardiRehab 064/T5: the parent saw no Maven process at one
instant, between two of the child's runs, and messaged it; the child
stopped its second full run, handed back uncommitted, and left an
`until [ -f …exit ]; do sleep 10; done` loop waiting on a file nothing
would write. The parent ran the full check and committed for it.

**A child can also stall without a word.** When its API calls fail, a
subagent stops mid-task and no notice ever comes: silence looks the same
as work. With each spawn the parent arms a watchdog, a background check
that ends when the child's transcript has not grown for 15 minutes (or
after a cap), so a stall wakes the parent. The silence counts from when
the watchdog is armed, not from the transcript's last write: a child
resumed after a pause would otherwise be flagged at once (002/T8). It then checks the repos for
the child's work, reads the transcript's last entries, and resumes the
child on its own transcript with a message (a subagent) or `--resume` (a
headless child), saying what it had done. Learned at Healic 002/T6: the
child stopped 13 minutes in, while reading, and was found 7.5 hours later
when the owner said "go on".

## After the last task
**One review.** The drift audit holds the code to the spec, so a defect
the spec never imagined passes it: an endpoint that answers anyone, a
secret written to a log, two requests that race. So the parent reviews
what the feature changed, in each product repo, on its feature branch:
- `/code-review`, at the level the project's additions name, `low` when
  they name none. Never `max` or `ultra` unless the owner asks: those
  start many reviewers and cost the most.
- `/security-review` as well, when the plan's **Security review** says yes.

These are skills, which a headless child cannot run, so the parent runs
them. A review skill reads the diff of the folder its session started
in. When the feature lives in its own worktree, run the skill from a
session started there, or review `git diff origin/main...HEAD` in that
worktree by the skill's method (FruitFitz 029/T13: `/security-review`
read the main folder's empty diff, and the review was done by hand). A finding is sorted like anything a child left: made by this
feature, it is fixed in the feature, by a fix task the parent adds; there
before, it is an issue (`issue-log.md`). A fix task changes only what its
ACs state. Behaviour that its text adds with no AC has no test and is not
checked against the spec: give it an AC or leave it to an issue. Learned
at Healic 001/T15: the task's text, not an AC, said a failure notice
should name "the statuses known by then". The child did, and a failed
push was then reported `OK`. A finding the parent judges wrong
goes in the report with the reason, never silently dropped.

**What to understand.** The owner approves every spec and plan and answers
every stop, and each answer is only as good as the owner's grasp of the
code underneath. Children write the code and the parent reads reports, so
nothing else in the loop builds that grasp. The report ends with five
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
A child need not be a subagent of the parent's own session. Where the
owner has more than one account on the machine, the parent may start a
child as a headless session on another account, so the feature does not
stop when one account's usage limit ends. The workflow is the same
whichever account runs a child and however many accounts there are: the
same prompt, the same one task, the same checks by the parent afterwards.
Accounts may be added, removed or swapped without changing any of it.

- **Which accounts.** A fact of the machine, not of this practice: the
  owner says which may be used, and the project keeps the list where it
  keeps such facts. The parent does not guess one and does not sign in
  to one.
- **How.** One command starts the child with its prompt from a file, its
  model, and the tools a child has and no more; the child's last message
  is its report. The project keeps that command as a script beside its
  feature-loop skill.
- **A headless child cannot ask.** Its prompt says so: on a decision the
  spec does not cover it stops, changes nothing more and reports. It
  pushes nothing.
- **The parent stays where it is.** When the parent's own account runs
  out, the children already started finish and commit; the parent checks
  them when it is back. A child cut off before it finishes, by its
  account's limit or because it stalled, is continued, never started
  over: resumed on its own transcript when it can be, or else a fresh
  child, on any account the owner switched on, picks up its uncommitted
  work. The parent leaves the working tree as it is, and the new child's
  prompt says what the cut-off child had done and that the diff is to be
  carried on from, not redone. The work is thrown away only when the
  diff is unusable, and the report says why. Two children never write
  the same task at once.
- **Which account for which child.** Whichever has room:
  `claude-pick --which` names it (`account-label.md` → Which account to
  use), and `run-child.sh` takes the part after `claude-`. The model is
  picked from the task, as always, not from the account.
- **What a headless child does not get.** Claude in Chrome reaches an
  interactive session only, not a headless one, even on an account that
  has it. A browser served as an MCP server, such as claude-in-firefox
  (README, Companion tools), does reach a headless child, in Claude's own
  profile, and only one session at a time can drive it. A by-hand check in
  the owner's real browser is the owner's, or an interactive session's,
  not a child's.

### Talking to a headless child
A subagent can be messaged after it reports; a headless child on another
account is out of reach of the parent's message tool. When the parent
may need to reach one, it starts the child in **talk mode**, where the
child takes its prompt as the first of a stream of messages instead of
one fixed prompt (the project's script, `--talk`).

- **While it works.** The parent sends a line (the project's send
  script); it reaches the child between two of its steps, marked as from
  the parent, and the child takes it as the owner's word passed through
  the parent. Send only what changes the child's course: an answer to
  what it is stuck on, a finding from an earlier task it lacks, "stop
  and report". Never a new task, never a second one.
- **Watching first.** The child's events stream to a file as they
  happen. The parent reads that before it writes, so a message answers
  what the child is doing now, not what it was doing when last checked.
- **After it reports.** The session ends at the child's first result with
  none of its background work still running; a message sent later is
  refused, not lost. To go on, the parent resumes that session with the
  follow-up as its prompt (`--talk --resume <session id>`): same account,
  same model, the child's whole context kept. That is how a half-finished
  child is carried on (above), instead of a fresh one rereading its files.
- **A message is not an approval.** A push, a merge, a deploy or a
  decision the spec leaves open is still the owner's, asked in the
  parent's session. The parent relays the owner's answer word for word,
  and says it is the owner's.
- **The report stays the record.** What the child was told mid-run goes
  into the parent's run report beside the child's own, one line each.

## Two children at once
One at a time is the rule. Two may run together only when all of this
holds:
- the owner has said parallel runs are wanted, for this run or this
  pair: a yes does not carry over to the next feature, and a task list
  that pairs tasks is a plan, not the owner's yes;
- the two tasks touch different product repos (one on web, one on the
  app), never the same repo;
- neither needs the result of the other, nor of any task not yet ticked.

Then:
- **The spec repo has one writer.** At most one running child ticks the
  task list and commits there. Every other child commits nothing in the
  spec repo and does not edit the task list: it writes its result (shas,
  what ran, notes for later tasks) to a hand-back file the parent named,
  may edit its own surface's map, and the parent ticks and commits for
  it after checking.
- **The parent writes between the children.** It commits by explicit
  path, and never touches a file a running child may be editing. Issues
  and changes to a task's text wait until no child is writing there.
- **The machine still sets the pace.** Each child runs its own checks
  one at a time and looks at free memory before a full one. Two full
  test suites at once is the ceiling on a workstation; a third child
  waits.
- **The order is still the task list's.** A task runs early only because
  nothing it needs is open; the parent says so in the child's prompt, so
  the child does not refuse over an unticked earlier task, and the
  parent's report says which tasks ran together.

## Budget
Each child aims for well under 100k tokens. Going over is allowed when the
task genuinely needs it; the child finishes and says why in its report. Going
far over (roughly 2×) means the task was too big, so stop and report. The
parent stays cheap by reading reports, not files.

Two counts tell a task's size, and they differ by several times:
- **the child's own,** what one context holds: the budget above and its
  2× line are in this count, and the child watches it;
- **the harness's,** which the parent sees when a child ends: the sum of
  every turn, cache reads included. Held to the 2× line, it would stop
  nearly every task.

The parent reports the harness's count for each task, since it is the
one that is measured, and pauses for size only past a much higher line,
which the project sets (the feature-loop skill's additions).

## Nothing the task did not ask for
The parent adds no guard of its own that costs the owner time or money:
repeated CI runs "in case it is flaky", an extra full build, a review
beyond the one after the last task. If it thinks one is needed, it asks. The checks a task runs are
its Verify line and the repo's Checks (`verification-harness.md` → CI
before a merge).

## Machine limits
The loop runs on someone's workstation, often while they work on it.
Children run verify steps cheapest first. They never add a heavy step (full
production build, whole test suite in watch mode, dev server) that the task
does not ask for. When a task does require one, cap it so it cannot take the
machine down, and leave interactive checks (click through the running app) to
the human.

**The limits are per machine.** A project is often worked on from more than
one machine (`machines.md`), and what a small one must ration a large one
need not. One table holds the machines, a row each
(`machines.md` → Each machine's limits):
- **how to tell it**: its `hostname`, or its core count (`nproc`) where the
  name is not known;
- **checks**: low priority (`nice -n 19`) and one at a time, or full
  priority with the slow checks side by side once the cheap ones pass;
- **loops at once**: how many feature loops may run on it together, each in
  its own worktree.

Before the first child, the parent runs `hostname; nproc` and hands every
child that machine's row. On a machine the table does not list, it uses the
strictest row and asks the owner for a new one.

Two loops on one machine are safe only where their checkouts share nothing a
test writes or holds: a database, a fixed port, a file outside the checkout.
Whatever they must share is taken in turn behind a lock (`flock`), and the
machine's row names the lock.
