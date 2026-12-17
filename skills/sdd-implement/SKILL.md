---
name: sdd-implement
description: Execute exactly one task from a feature's tasks.md. Use for each implementation step.
---
Arguments: `<NNN-slug> <Tn>` → $ARGUMENTS

Spec repo state:
!`git status --short && git log --oneline -3`

Project additions: `.claude/skill-additions/sdd-implement.md`, if it exists.
Read it first; where it and this file differ, it wins.

0. **Delegate first.** If this session holds anything beyond this one task
   (a feature parent, a planning conversation, earlier tasks), do **not**
   run the steps below here. You are the parent: spawn one fresh child with
   the Agent tool, following `playbook/practices/feature-loop.md`. Pick the
   model per its table, hand over the self-contained prompt it describes,
   then do its "After each child" checks. Only a fresh child, or a session
   started for this task alone, continues to step 1. Why:
   `playbook/practices/agent-delegation.md`.
1. Read `CLAUDE.md`. Then read the feature's documents **by section**
   (`playbook/practices/token-budgets.md` → Other levers): `tasks.md`'s
   preamble (up to the first task) and your task whole; in `spec.md` and
   `plan.md`, the sections and rows your task cites by ID (R, AC, D, C,
   Q, Risk, "→ Contract" and the like), found with `grep -n` and read by
   line range; in `map/<surface>.md`, its headings and the rows you will
   use or change. Follow a cross-reference where one leads; when unsure
   whether a section applies, read it.
2. Refuse if any earlier task is unchecked.
3. Read the task's `Read:` list. **That is your whole budget.** If you need a
   file it doesn't list, stop and report which file and why — do not go
   hunting, and do not grep the product repos. They are large enough that a
   blind search is the single most expensive mistake available to you.
4. Implement only that task. If you hit a decision the spec doesn't cover,
   STOP and ask — do not invent a requirement. If you notice a problem
   outside the task, don't fix it. Report it with `file:line` and the sha
   so it can be filed in `issues/`. When running solo, file it yourself.
   A code comment names other code by its function, never by its line
   number: the next edit moves the line, and the comment then points at
   the wrong code. (the records app's 011/T6–T7, 17 Dec 2026: test comments citing
   sale-service lines went stale within the hour, twice.)
5. Run the task's verify command. Send a full run's output to a file and
   read its totals and failures (`grep` for the runner's summary and
   failure lines); open more of the log only for a failure you are
   fixing. Show me the totals and any failure.
   To run a test against the code as it was (proving it red), set your
   change aside with a temporary commit or a copy of the files, never
   `git stash`: every checkout and worktree of a repo shares one stash
   stack, and another session's `pop` can take your change or you
   theirs. (the records app's 004/T11, 10 Dec 2026: a child stashed its fix in a
   worktree, on top of the owner's five stashes from other branches.)
6. If red: show the failure and stop. Do not "fix forward" into the next task.
   One red is yours to fix: an older feature's test that states the old
   truth your task changes (a menu list, a count). Update its expected
   value to the new truth; never narrow the assertion (a `slice`, a
   dropped item) so it no longer checks the whole, which turns it green
   and blind at once. (FruitFitz 018/T10 sliced two menu tests to their
   first three entries when it added a menu item.)
7. If green, commit in each product repo the task touched:
   `<type>(NNN/Tn): <msg> [<ids>]`
   Then in this repo: tick the checkbox, record one sha per repo on the
   task's `Shas:` line, update the `map/<surface>.md` rows your change
   moved (where the project keeps maps), and commit them together as
   `tasks(NNN): tick Tn`. (the records app's 004/T5 and 005/T4: two children ticked
   without the map, and the parent wrote it after.)
   The shas are the only link between this spec and the code satisfying it.
   A ticked task with no shas is an unverifiable claim. Take each sha from
   `git rev-parse HEAD` in that repo, never from memory, and check it with
   `git cat-file -t <sha>` (it says `commit`) before the tick's commit.
   (the records app's 004/T6, 9 Dec 2026: a child typed a 40-character sha that did
   not exist, and caught it only by chance.)
8. Do not start the next task.

Repo owners and the `gh` account to use are in `CLAUDE.md`'s table of
product repos. Don't assume; check `git remote -v`.
