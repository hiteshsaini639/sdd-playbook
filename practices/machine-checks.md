# Machine checks

A rule an agent has to remember is a rule it will one day forget, on a day
nobody is watching. A rule a machine can check is checked by one: the
breach is refused before the commit, with the fix in the refusal, instead
of found by an audit weeks later.

## What gets a check
A rule earns one when it is mechanical (a pattern, a presence, a count)
and breaking it costs more than the check. Judgement stays with the review
and the drift audit (`feature-loop.md` → After the last task).

| Rule | Checked by |
|---|---|
| A commit subject is `type(scope): message` or `type: message` | `commit-msg`, every repo |
| A commit that changes product code names its task (`012/T4`) | `commit-msg`, product repos and a single repo's code folders; on every machine, CI on each pull request (`templates/ci-commit-check.yml`, through the product repo's own spec) |
| A tick records a sha on its task's `Shas:` line, or `none (<why no commit>)`, and no placeholder beside it (`SPECSHA`, `<sha>`, `TODO`) [1]. Any `<…>` on that line reads as a placeholder, so a result written there names a pattern without angle brackets (`MRN- and the patient id`, not `MRN-<patientId>`) | `commit-msg`, the spec repo |
| No sweeping stage (`git add -A`, `git commit -a`), no `--no-verify` | the Claude Code guard |
| An amend names the commit it rewrites: `[ "$(git rev-parse HEAD)" = <sha> ] && git commit --amend` (`side-sessions.md`) | the Claude Code guard |
| No wait loop (`while`, `until`) over `pgrep -f` or `pkill -f`: it matches its own shell and never ends | the Claude Code guard, which skips heredoc bodies and single-quoted text, so a doc or a message that names the rule passes [2] |
| A lesson on a playbook branch is merged into `main` and pushed the day it is written (`multi-repo-sdd.md` → Keeping the playbook current) | `machine/unmerged-lessons`, listed at every session start (`link.sh --session`) and by `sync-projects` |
| A constitution rule code can break (an enum stored by ordinal, a client list restating the server's) | a test or lint in that product repo, under its **Checks** |
| Nothing merges into `main` with a red check | the host's branch protection |

Two kinds of product commit pass without a task: one that changes only
Markdown, and a release (`chore(release): …`). Anything else that changes
code without a task needs a spec, or the check needs fixing.

## The hooks
`playbook/hooks/`, installed from the spec repo's root:
```
playbook/hooks/link.sh spec <product folder>...    # or: single <code folder>...
```
- `git/commit-msg` is linked into each repo's git hooks, with the repo's
  role (`sdd.role`) and a single repo's code folders (`sdd.codePaths`) in
  its git config. Git versions neither, so a fresh clone has no check.
  A repo whose hooks folder sits in its work tree (husky sets
  `core.hooksPath=.husky`) is left alone and reported: that folder is
  versioned, so a link there would put one machine's path in the team's
  repo. `link.sh` gives instead the line that chains the check from the
  repo's own `commit-msg`, by a path from the repo to the playbook that
  is the same on every machine. It goes in through the repo's own spec;
  until then the commit check is off there [3].
- A repo running the commit check with no role is refused, with the fix:
  the hook runs only where it was linked, so a missing role is a set-up
  gone wrong. A repo the playbook does not govern says so:
  `git config sdd.role none`.
- `claude/guard-git.py` (the Bash guard: git's rules, and the wait loop
  above) is a Claude Code hook in the project's
  `.claude/settings.json`, which is committed. It runs in every session
  started in the project, headless children of the feature loop included.
- `claude/guard-heavy.py`, beside it, refuses `npm run <script> --
  --flag` when the script already passes that flag, on every machine. On
  a machine that turned the memory ceiling on (`machine/install.sh`), it
  also refuses a test run, lint, type check, build, or commit whose husky
  hook runs them, unless it runs through `machine/capped` (`machines.md` →
  Memory and network on a laptop) [4]. A session that started before the guard was
  installed does not have it until it restarts.
- **A hook that `link.sh` installs runs in every project, on every machine
  its people use** (a Mac, a cloud session, a colleague's desktop). A rule
  that holds for one machine alone is turned on by that machine
  (`machine/install.sh`), never by the project [5].
- A **session start** beside it in `.claude/settings.json` fetches
  `playbook/` if the clone lacks it and re-runs `link.sh`, quietly. So a
  fresh clone, a cloud session's among them, links itself when Claude
  Code starts in it. It says so when it cannot: a cloud session reaches
  the playbook only if `.gitmodules` names it by an `https://` address
  the session can read, not a host alias from one machine's ssh config.
  A person committing in a fresh clone before any session runs `link.sh`
  once.
- **The hooks are tested** (`tests/hooks.test.py`, in `tests/run.sh` and
  CI): a case for each rule, with the command that taught it. A change to
  a hook adds its case and shows the case fails without the change [6].
- **A check a git hook runs drops git's variables before it runs git
  anywhere else** (`git rev-parse --local-env-vars`). A hook inherits
  `GIT_DIR` and `GIT_INDEX_FILE`, so a `git init` in a temp folder lands
  in the hook's repo [7].

## Rules
- **A refusal names the rule and the fix.** One that only says "invalid"
  sends the agent hunting.
- **No way around it for an agent.** A person can still pass
  `--no-verify` to git; the guard refuses it to an agent. When a check is
  wrong, fix the check, here, for every project.
- **A rule broken twice gets a check.** The second breach is the evidence,
  as for any practice here.
- **Try a check on history before turning it on.**
  `git log --format=%H | playbook/hooks/git/commit-msg --rev` lists every
  commit it would have refused, and exits 1 if there is one, which is how
  CI runs it. A check that would have refused good work
  is wrong, not strict.
- **Run a new script test twice in a row on one machine.** A build server
  starts empty, a laptop does not: images, folders and databases of the
  run before are still there. The test removes its own at the start, not
  only at the end [9].
- **Branch protection is the owner's**, set on the host. An agent files a
  missing one as an issue and never changes it.
  Before a plan relies on a required check, confirm the host offers one
  for that repository: GitHub gives a private repository on a free plan,
  a person's or an organization's, neither rulesets nor branch protection (`gh api
  repos/<owner>/<repo>/rules/branches/<branch>` answers 403). Then the gate
  is the step that deploys, with a runbook step before the merge [8].

## Where these rules came from
1. The records app's 002/T1 ticked `backend 1a4d54ef; spec repo SPECSHA`,
   and the one real sha let it pass. Its 003/T8 wrote `MRN-<patientId>`
   as a result on that line.
2. The health app's 068/T6 (2026-12-09): the wait loop came back after the
   child prompt said it. The guard's first version refused the commit
   that documented it.
3. Setting up the records app's backend (30 Nov 2026), before the link
   was made.
4. The cap on Jest's workers was written down at the records app's 001/T1,
   and still a parent's prompt doubled the flag at 006/T1 (2026-12-16):
   Jest started 20 workers and the laptop hung for 30 minutes.
5. Before the playbook was first shared (2026-12-16): the memory guard
   refused every test run outside `capped`, and `capped` on a Mac read no
   free memory, waited 10 minutes and refused.
6. The hook tests' first run (16 Dec 2026) found a wait loop with an
   option before `-f` (`pkill -0 -f jest`) passing the guard.
7. The hook tests on their first day (16 Dec 2026): run by the pre-commit
   hook in a linked worktree, they marked the playbook's checkout bare and
   staged a file in another session's index.
8. The health app's 062 planned a ruleset its account could not have
   (2026-11-22).
   It came back in a client's 071 (2026-12-17), a fix that left "make the
   check required" to the owner on a free organization; the CI template's
   header now asks the question.
9. The school's app (2026-12-26): a release script copies the database when
   the new version's migrations differ from the running one's. Its test
   passed on the day it was written and failed on the next run, which found
   its own last images and rightly saw no difference.
