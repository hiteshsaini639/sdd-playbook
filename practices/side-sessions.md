# Working beside another session

An owner may run two sessions on one machine at once: a feature loop in
one, issues or a second feature in the other. The second session's work
must not break, slow or pollute the first. Everything the two share is
the risk: checkouts, branches, the index, files both edit, ports, the
local database, global settings.

## Rules for the side session
- **Its own checkout.** A `git worktree` for any repo the other session
  has checked out, product repos and the spec repo alike. Never switch
  the branch of a shared checkout. Where it goes: `project-files.md`.
  A new worktree has none of the
  checkout's untracked setup: before its first commit or check, read the
  project's checks file for what to link or copy in (`node_modules`, a
  hooks helper such as husky 8's `.husky/_/`, a local env file). (the records app,
  2026-12-08 and again 2026-12-11: a worktree's first commit failed on a
  missing `.husky/_/husky.sh`; the second time the project's checks file
  already said so, unread at the moment the worktree was made.)
- **Stage by path.** Never `git add -A` or `git commit -a` in a shared
  checkout: it sweeps up the other session's work. Leave its untracked
  files alone.
- **Never amend, rebase or reset a commit in a shared checkout.** The
  other session may have committed since your last one, so `HEAD` is
  then its commit: fix yours with a new commit. Chain a commit to the
  edit it records with `&&`, so a failed edit commits nothing. (the
  records app, 2026-12-16: a spec edit failed, the `;`-chained commit went ahead with
  one file, and the `--amend` that followed rewrote the 005 session's
  "tick T13" instead; the reflog gave its commit back. On 18 Dec a session
  amended on two shared mains, its own commits by luck: the guard now
  refuses an amend that does not first name the commit it means.)
- **A worktree holding a submodule** (a spec repo's `playbook/`) is never
  moved, and is removed with `git worktree remove --force` once its
  `git status` is clean and its branch merged: git refuses both without
  `--force`.
- **A pipe breaks the chain.** `git merge … | tail -1 && git push` pushes
  after a failed merge: a pipe exits with its last command's status. A
  step whose failure must stop the next is chained unpiped, with `&&`.
  `set -e` at the top of Claude Code's Bash command does nothing; inside
  `bash -c 'set -euo pipefail; …'` it works. Before a push, look at what
  it sends: `git log origin/main..main`. (The playbook, 2026-12-16: a
  merge failed on another session's new commit, and the push went ahead
  and sent that commit unread. Later that day a `set -e` command went on
  past a failed check.)
- **Its own files.** Files the other session edits (its feature's
  folder, the maps it updates, the issue index, the release tracker) are
  touched only with care: pull first, commit small, and never while it is
  mid-edit there.
- **No shared ports or local database** while the other session runs
  local checks. The project's runbook names its ports. Looking first is
  not enough: a check made at the start sees only who was running then,
  and the other session can start a moment later. The shared thing
  guards itself (below).
- **Nothing global.** No `gh auth switch`, no global git config, no
  change to the machine's tool versions: they change the other session
  too. When `gh` answers 404 on a repo you can push to, another account
  is active: give the one command its own token,
  `GH_TOKEN=$(gh auth token --user <account>) gh run list`, and leave the
  active account alone. (life-app, 2026-11-22: `gh run list` 404 under
  another account while checking a deploy.)
- **Servers it starts, it stops.** A local server this session or its
  children started is stopped as soon as it is no longer needed. One it
  did not start is never stopped: it waits or asks.

## Shared resources guard themselves
Two sessions that share a local test database will, sooner or later, run
their tests at once. Each run's reset empties the other's rows, so both
fail, or one hangs for hours, on code that has no defect. A rule each
agent must remember does not stop this. The test command itself does.
- **The lock lives on the resource.** For a Postgres test database, the
  test command takes an advisory lock (`pg_advisory_lock`) on that
  database before its first reset and holds it on one connection for the
  whole run. It names itself in `application_name` (checkout, pid, start
  time), so a second run waits and prints who it waits for. Postgres frees
  the lock the moment the holder's connection drops: a crashed or killed
  run leaves nothing stale, which a lock file cannot promise.
- **One lock per run.** The root command takes it and passes it down (an
  environment variable), so the packages it runs in turn do not wait on
  their own parent. A package run alone takes it itself.
- **A file run by hand is a run too.** A single test file started past the
  test command takes no lock, so two at once on one database fail each
  other, in one session as in two. Run one file per database at a time, or
  have the tests' shared set-up take the lock. (24 Dec 2026: two of one
  package's files, started together by hand, failed on sound code.)
- **Every test file has a time limit.** A run that still meets trouble
  fails in minutes, naming the file, instead of hanging.
- A test database per checkout removes the wait altogether, at the cost
  of setup per worktree. The lock is the smaller first step, and the same
  pattern serves anything else the checkouts share.

**A check database shared by every branch** keeps the migrations of the
branch that last filled it, so one that was renumbered or never merged fails
the check on another branch. Give each checkout its own, or a fresh one each
run. Until then, read a migration error there against the migrations the
database says it has. (21 Dec 2026: a production-image check failed on a
number another feature had drafted and since renumbered.)

## When the work meets
A commit on a shared branch is pushed as soon as it is made, so the other
session pulls a small change rather than a conflict. Where both must
change one file, the side session goes second.
