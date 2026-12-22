# Long and background runs

An agent that starts something it cannot watch must know how it will wait
for it and how it will stop it. Each rule below was broken once, by a
session that reported done while its run went on, or waited forever. The
feature loop pastes the Rules into every child's prompt
(`feature-loop.md` → What the parent hands the child); any other session
reads them before its first long or background run.

## Rules
- **Foreground first.** A long command runs in the foreground with a
  generous timeout and its output to a file. Read the file's totals and
  failures, and more of it only for a failure you are fixing.
- **Past the tool's foreground limit, in the background, waited on by its
  pid.** Start it with its output to a file, then wait with short
  foreground checks of `kill -0 <pid>`. Never hand back while a run of
  your own is still going.
- **Never wait behind a loop over `pgrep -f` or `pkill -f`.** Its pattern
  matches the loop's own shell, so it never ends.
- **A background run names its folder in the command:**
  `npm --prefix backend test > log &`, or `(cd backend && npm test) > log &`.
  In `cd backend && npm test &` the `&` takes the `cd` with it, and the
  next command runs in the old folder.
- **A server is stopped by its own pid:** the one listening on its port
  (`ss -ltnp`), or the one its start-up line prints. `$!` is the shell or
  wrapper that launched it; killing that leaves the server running.
- **A program and everything under it is stopped as a group, then
  looked for by what it runs.** `kill -- -<pgid>` takes the whole process
  group (`ps -o pgid= -p <pid>`); a hand-written walk of the tree misses a
  level easily (in bash, a recursive function whose loop variable is not
  `local` prints the wrong pids). Then look for it by its own command line
  (the folder, model or prompt file it was given), not only by its
  launcher's name: a child whose launcher died is adopted by init and
  runs on unseen.
- **A network command gets a time limit:** `timeout 120 git push …`, and
  one retry if it times out. With none, a dead connection waits forever,
  and the child sits "waiting on its own work" with nothing to show.
- **A watch on a log is first run over the lines already in it.** Before
  you rely on a filter (`grep`, `awk`, a script) to tell you when
  something happens, feed it the log as it stands and see it print the
  lines you expect. A filter that matches nothing is silent, and silence
  reads as "nothing happened yet". Parse structured logs as JSON rather
  than match their text: spacing and key order are not yours to assume.
  Then test it live as well: append a line to the log while the watch
  runs and see it come through within seconds. A pipe over a finished
  file flushes at its end and passes; under `tail -F` every stage must
  pass each line on as it reads it. `grep` needs `--line-buffered`;
  `mawk` (Ubuntu's `awk`) reads its input in blocks, and `fflush()` does
  not change that: use `mawk -W interactive`, or drop awk from the pipe.
- **Before you hand back, stop every background shell and run you
  started, and say which.**

## Where these rules came from
- Network time limit: FruitFitz 035/T4 (18 Dec 2026), a child's
  `git push` hung for two hours after its commits; the parent found it by
  `ps`, stopped it, and the retry took seconds.
- Foreground limit: FruitFitz 029, a full test of about ten minutes
  against a 600 s limit; two children handed back mid-run, one with its
  work uncommitted.
- `pgrep -f`: the health app's 065 (7 Dec 2026), a child handed back with two
  such loops running. At 068/T6 (9 Dec) a child wrote one again with the
  rule in its prompt, so the Bash guard now refuses one
  (`machine-checks.md`).
- The folder: the records app's 003/T3, a check ran from the spec repo and failed on
  a missing `package.json`.
- The server: the records app's 003/T9, the app ran a minute longer against the
  database after `kill $!`.
- The log watch: the clinics app's dev demo (16 Dec 2026). A grep for
  `"message":"M2_` missed every line, because the log writes
  `"message": "M2_…"`. The watch stayed silent through ABDM's link
  confirmation and two data requests, and the owner waited on it for
  15 minutes. Two days later, on the next demo (18 Dec), a narrowed watch
  ended in `awk '…{print; fflush()}'`, and `mawk` held every line from
  08:28: a send the owner was asking about went unreported for 18
  minutes. Run over the file's lines, that pipe would have passed.
- The group: the clinics app's 018/T10 (22 Dec 2026). A child on the
  wrong account was stopped by a recursive bash function walking its
  tree; the loop variable was global, so the child's own `claude` process
  was never in the list. The check afterwards looked for the launcher's
  name, found none, and said "nothing left". The orphan worked on in the
  same worktrees for five minutes beside its replacement, which found it.
- Stop what you started: one child's three wait loops ran for 85 minutes
  unnoticed (`feature-loop.md` → After each child).
