---
name: sdd-tasks
description: Break an approved plan into ordered, verifiable tasks. Use after plan.md is Approved.
---
Feature: $ARGUMENTS

Project additions: `.claude/skill-additions/sdd-tasks.md`, if it exists. Read
it first; where it and this file differ, it wins.

1. Read `spec.md` and `plan.md` for $ARGUMENTS.
2. Create `tasks.md` from `playbook/templates/tasks.md`, with the changes the
   additions' **The template** section makes. (A project that
   still keeps its own `specs/_templates/` uses that copy until it switches:
   `playbook/practices/multi-repo-sdd.md` → Keeping the playbook current.)
   Rules:
   - T1 is the enum/schema change if there is one. T2 is the failing AC tests.
     **Its text asks that each test be red for the missing feature alone:**
     the agent passes a hand-written sample of the markup or answer the plan
     names through the test's own helpers once, and sees it pass; a
     repository is faked at the database driver alone: the test runs the
     repository's own methods over a fake collection (`find`,
     `insertOne`, `updateOne`), so what it stores and returns is what
     production stores and returns; a service method the test cannot run
     answers in its own return type, built as the real one builds it (a
     field it drops is dropped). No test passes on data production never
     has (the records app's 005/T7: T2's fake `getById` returned the
     whole record, the real one drops the clinic and creator the edit hook
     needed, and only T7's compile error found it; then 005/T18, with
     the "built as the real one" rule already written: a fake
     `createRecord` stored the whole upload, the real one copies a fixed
     list of fields and dropped the clinic, so every wellness record was
     linked and never sent, found only in the sandbox); a record the test deletes, edits or moves is put in
     that state the way the product's own route puts it (the records
     app's 005/T11: every "deleted reading" test set `deletedAt`, but the
     app deletes a reading by removing its marker, and only the drift
     audit found that shape untested); a test of who may do something
     goes through the route with that login's roles, never by handing the
     service the actor it would get (the records app's 005/T13: a
     "Doctor's edit is saved" test passed the service a Doctor actor the
     route never sends, so it missed the family check that refuses every
     Doctor); a test of
     where something sits bounds it on both sides (after this heading and
     before the next one), not on one. (Life-app 008, 22 Nov 2026: a text
     helper read every tag as a space, so no correct markup could meet the
     test, and T2 had to rewrite it; a placement test checked only "after
     the heading", so a box under the wrong heading passed until the drift
     audit.)
   - **Slice vertically** (`playbook/practices/vertical-slices.md`). A task
     that changes a contract either carries its clients or is immediately
     followed by the task that does. Never schedule all of one client and
     then all of another — if the task list has a run of same-surface tasks
     longer than two, re-slice it.
   - The backfill task precedes any task that assumes coded values.
   - A task that adds a check before an act (a link, a send, a write)
     names every path that takes that act, found from the act's callers,
     not only the path that showed the gap. A fix task the parent adds
     follows this too. (the records app's 011, 18 Dec 2026: a fix refused a
     waiting record of another patient on a save; the link token's arrival
     linked it as well, and only the security review found it.)
   - Each task names its surfaces and lists the **exact files** the
     implementing agent may read. That list is the agent's whole budget, so it
     must be sufficient — an agent that has to stop and ask for one more file
     costs more than one you listed generously.
   - Each task has a concrete verify command with its expected outcome, e.g.
     "AC1, AC3 pass; AC2 still red". It names the repo's check tiers
     (`playbook/practices/verification-harness.md`) instead of restating
     their commands.
   - **A verify names only tests the task can turn green.** A test whose
     set-up needs what a later task builds (a row only a later write makes,
     a route a later task adds) goes green with that later task, and is
     named in that task's verify. (FruitFitz 029/T3: four sender tests made
     their message by giving a task, which only T5 made ask; T3 could not
     pass its verify and stopped for a decision.) The failing-tests task
     says it too: each test is built only on routes, pages and rows its
     named task or an earlier one makes, or it moves to the task that
     makes them. A task that adds a route or a page lists the suite's
     every-route and every-page tests in its Read. (life-app 009/T5, the
     lesson's second time: two risk tests T2 wrote on the add and remove
     routes were given to the edit task; and two older sweep tests broke
     on its new route and page.) Trace each green test's path through
     the code for a gate that needs a later task's piece (a registry that
     refuses an unknown type, a flag, a lookup table): the earlier task
     registers a stub of that piece. (the records app's 005, the lesson's third
     time: linking a day was due in T6, but creating its care context
     refuses a type with no builder, which T9 made; the map said so, and
     only T2's trial run of the answer found it.) The task that registers
     the stub lists in its Read the suite's every-type checks and the
     tests that use that type as the one not registered: both break on
     it. (the records app's 005/T6: the NRCES check wanted a validated bundle for
     every registered type, and three older tests used WellnessRecord as
     "the type with no builder"; T6 stopped on the first.)
     A task that gives a class a new dependency (a constructor parameter,
     a provider) lists in its Read every test that builds that class for
     real, and the shared test worlds they build it through:
     `git grep -l <Class> -- '*.spec.*' '*/testing/*'` finds them while
     the tasks are written. (the records app's 011/T3, 17 Dec 2026, the
     005/T6 lesson in a new shape: a new builder joined the registry's
     constructor; six specs that build the real registry, three of them
     through a shared test world, failed to resolve it; the child stopped
     twice before committing, to ask for files its Read did not list.)
   - Each task leaves every touched repo's test command runnable.
   - **A plan decision that adds a branch gets a test**, in the task
     that builds it, named for the AC or Risk the branch serves, even
     when no AC names the branch itself. Untested, a branch rests on what
     the framework is believed to do. (the health app's 067, 1 Dec 2026: D12
     reset a failed video answer "when it has a content type", but Spring
     7 clears the type before the error handler runs, so the branch never
     ran and the 500 went out with the video's length. Nothing tested it
     until the drift audit.)
   - **A name a task gives must be writable where it goes.** A class, a
     file, a key or a test group a task text names is legal in that
     language and follows the surface's own naming rule, which the task
     cites instead of restating. A child told to write a name that cannot
     be written invents one, and two children invent two (a Java class
     "named `024`").
   - The last task is always the drift audit.
   - Usually 6–15 tasks: fewer may be too coarse, more may want a split.
     Another count says why in a line under the ordering rules. A fix
     that fits `playbook/templates/fix.md` is one file, with 1–3 tasks.
3. Estimate each task against the per-task budget in `CLAUDE.md`. Flag any
   task you think will exceed it and propose the split.
4. Stop and show me.
