# sdd-playbook

An opinionated playbook for building production software with AI coding
agents: a spec before code, one task per agent, checks that refuse a broken
rule, and every lesson written where the next session will read it. Learned
on real projects and reused across them. Only the general rules live here,
each with the story that taught it; a project's own rules live in that
project's repo.

Consumed as a git submodule at `playbook/` in a project's spec repo.

## Start here
**Who it is for.** One owner or a small team building with Claude Code,
with product code in one or more repos and a spec repo above them
(`practices/multi-repo-sdd.md`). It is one person's working method, made
general: not a supported framework, and not tool-neutral. The skills and
hooks are Claude Code's, and `machine/` is for a Linux laptop with GNOME
and systemd. Take what fits.

**What it needs.** git, bash, python3 and Claude Code.

**Set up a project**, from the spec repo's root (the whole checklist:
`practices/new-project.md`):
```
git submodule add https://github.com/hiteshsaini639/sdd-playbook playbook
playbook/skills/link.sh                          # the skills, linked into .claude/skills/
playbook/hooks/link.sh spec <product folder>...  # or: single <code folder>...
```
Then commit `.claude/`: the skill links, and the hooks in `settings.json`.

**Optional, once per machine:**
- `playbook/mods/install.sh <account>...`: the account band and
  `claude-pick` for each Claude Code account on the machine. It also links
  each account's `CLAUDE.md` to `~/.claude/CLAUDE.md`
  (`practices/account-label.md`).
- `playbook/machine/install.sh`: the lid rule (it asks for sudo),
  keep-awake, pop-ups, fixed workspaces and the memory ceiling
  (`practices/machines.md`).

**The first feature.** `/sdd-spec <slug>`, then `/sdd-plan`, `/sdd-tasks`,
and `/sdd-feature` to run every task (or `/sdd-implement` for one). The
last task is the drift audit, `/sdd-drift`. Why each stage waits for the
one before: `practices/spec-driven-development.md`.

**Keeping it current:** `practices/multi-repo-sdd.md` → Keeping the
playbook current.

**Taking it out.**
- Skills: delete their links in `.claude/skills/`.
- Hooks: remove the playbook's entries from `.claude/settings.json`; in
  each repo, delete the `commit-msg` link from its git hooks folder and
  run `git config --unset sdd.role`; in `playbook/`, delete the
  `pre-commit` and `commit-msg` links.
- Mods: `CLAUDE_CONFIG_DIR=<account folder> claude plugin uninstall <mod>`
  for each account, and delete `~/.local/bin/claude-pick`.
- Machine: `claude-notify --uninstall`; `playbook/machine/workspaces.sh
  undo`; `systemctl --user disable --now claude-keep-awake`; then delete
  `~/.config/systemd/user/claude-keep-awake.service`, the
  `claude-keep-awake` and `claude-notify` links in `~/.local/bin/`,
  `~/.config/sdd-playbook/memory-ceiling`, and, with sudo,
  `/etc/systemd/logind.conf.d/lid-on-charger.conf`.

**Changing it.** A rule earns its place on a real project first (How this
grows, below). Run `tests/run.sh` before a commit, and open a pull request.

## Contents
- `practices/spec-driven-development.md` — the loop, and why code never leads
- `practices/ears-requirements.md` — writing requirements that can be tested
- `practices/vertical-slices.md` — why "backend first" produces the worst bugs
- `practices/decision-levels.md` — where a decision goes, by blast radius
- `practices/agent-delegation.md` — which model does what, and why
- `practices/feature-loop.md` — a parent running every task through fresh children, then one review
- `practices/background-runs.md` — a long or background run: how to wait on it and how to stop it, pasted into every child's prompt
- `practices/issue-log.md` — filing what you found but weren't asked to fix
- `practices/token-budgets.md` — making a large codebase cheap to navigate
- `practices/multi-repo-sdd.md` — one spec repo governing several code repos; the playbook's pin pushed and kept current
- `practices/localization.md` — storing meaning, not words
- `practices/new-user-help.md` — a tour of each main screen, a first page that grows with use, what was seen kept on the server
- `practices/forced-update.md` — the version gate in version 1, a minimum and a latest, fail open, the release order
- `practices/public-forms.md` — store first then mail, traps instead of a captcha, an inbox in the admin, and a privacy page checked against the live data
- `practices/transactional-mail.md` — local logs instead of sending, SMTP not a provider's API, one design readable everywhere
- `practices/whatsapp-messages.md` — what to settle first, a row before the call to Meta, replies before the first customer, a limit of one's own
- `practices/whatsapp-setup.md` — Meta box by box: the business, the app, the test number, the real one, the card, and what each refusal means
- `practices/whatsapp-screens.md` — the switch, sending by a press, messages that go by themselves, the inbox, the log, and the words for each
- `practices/replacing-paper.md` — keep the paper's shape, fix what it hides, sign-off locks a frozen month
- `practices/single-source-of-truth.md` — one home per fact; refer by ID, never restate
- `practices/verification-harness.md` — named checks per repo, test and smoke identities, done = green
- `practices/machine-checks.md` — a rule a machine can check is checked by one: the hooks, tests and branch protection
- `practices/local-run-check.md` — the by-hand check on a local run: when, standing local accounts, what gets recorded
- `practices/session-handoff.md` — a prompt file for the next session, taken once and deleted
- `practices/side-sessions.md` — a second session on the same machine, without breaking the first
- `practices/project-files.md` — one files folder beside each project, one index for the machine; nothing loose in the home folder
- `practices/production-setup.md` — the list before the first real user: the server closed, deploys, backups, error mails, watchers, renewals, each with what counts as done
- `practices/error-mails.md` — production's errors read from the server's own log: an alert for a new kind, a digest each morning, and what happens to each
- `practices/unattended-job-alerts.md` — a scheduled job proves its output; alerts for failed, never ran, machine down
- `practices/server-backups.md` — every database of a server copied, proved, stored outside and locked by one job: the choices, a new project, a new server, a restore, a hidden copy, what each email means
- `practices/production-deploys.md` — keep the running version by a tag, wait for healthy, go back by itself; the rollback run locally before it is needed; the hosting plan read before a release day
- `practices/rebuild-rehearsal.md` — a lost server rebuilt from the backup alone on a machine that can reach nobody: fetch, close, try, then unlock; once to correct the guide, once by its own text and timed
- `practices/learning-loop.md` — the same mistake never twice: each lesson written at once where it is read when it matters, a repeat made a check; at a release, the findings
- `practices/new-project.md` — the checklist that sets a new project up for all of this
- `practices/rebuild-from-legacy.md` — the old system as evidence: tag, inventory, count, cite
- `practices/api-surfaces.md` — one database client, public vs admin surfaces, errors, limits, resends, acting only on what the page shows, health
- `practices/auth-sessions.md` — access and refresh tokens, expiry, throttling, reset, bootstrap
- `practices/permissions.md` — roles as data, (role, type, verb), enforced by the route generator
- `practices/declarations.md` — one declaration per entity generates API, validation and admin screens
- `practices/data-conventions.md` — keys, convention columns, time, money, tenancy, migrations
- `practices/local-dev.md` — one command, fixed ports that fail rather than move, one env list
- `practices/glossary.md` — `CONTEXT.md`: what a word means here, and nothing else
- `practices/parked-work.md` — anything parked mid-task becomes a W file before work continues
- `practices/account-label.md` — every session names the account it runs on, above the prompt; which account has the login or connector a job needs, read before asking the owner to sign in
- `practices/machines.md` — the laptop keeps working shut on charger; pop-ups and fixed workspaces for many sessions; a spare machine only for one-off work started by hand
- `practices/ai-features.md` — look for it in every feature; a free local model for a narrow job, Claude for judgement; answer only or agent; one seam; the Claude CLI as a child that can only answer; the token
- `practices/ai-evals.md` — an eval set per AI step: properties, not exact answers; run before a model or prompt changes, never in the commit check
- `practices/local-models.md` — free models on our own machine, by job: cut-outs, tagging, OCR, speech, translation, small text models; when they save tokens; the licences a business can't use
- `practices/production-only-testing.md` — no staging: ship dark behind permissions, roll out by granting, migrations only add, a test business that can be emptied
- `skills/` — the Claude Code skills that run these practices; linked into a project (`skills/README.md`)
- `hooks/` — the git and Claude Code hooks that refuse a broken rule; installed by `hooks/link.sh`
- `mods/` — Claude Code mods every project shares; installed per account by `mods/install.sh`
- `server-backup/` — the nightly backup job, its set-up, its practice restore and its tests (`practices/server-backups.md`)
- `machine/` — per-machine setup: the lid rule, `claude-keep-awake`, `claude-notify` and `workspaces.sh`, installed by `machine/install.sh` (`practices/machines.md`); `sync-projects`, which moves every project's pin after a push here, and `unmerged-lessons`, which lists lessons left on a branch (`practices/multi-repo-sdd.md`)
- `templates/` — generic spec/plan/tasks/issue, a one-file fix, the constitution, and the issues and prompts READMEs; the skills read spec, plan, tasks and fix here, with each project's changes from its additions
- `work/` — the playbook's own parked work, mostly practices still being learned (`W<n>` files, `practices/parked-work.md`)
- `decisions/` — ADRs that apply to any project
  - `ADR-0001-proper-fix-first.md` — the proper fix by default; a shortcut only with its proper fix planned
  - `ADR-0002-production-only-testing.md` — one environment: trials on production behind permissions and a test business, no staging server
  - `ADR-0003-one-backup-job-for-a-server.md` — one job, store, opening key and watcher for every database on a server; a new project joins by existing

## Companion tools
Separate repos, general to any project, installed once per machine rather than per project.
- [claude-in-firefox](https://github.com/hiteshsaini639/claude-in-firefox) — Claude Code drives Firefox: an MCP server, a start script and a skill; Claude's own profile by default

## How this grows
A practice earns its place here by being learned the hard way on a real
project, not by sounding correct. When something in a project repo turns out
to generalise, it moves up (`practices/learning-loop.md`). Keep each file short enough to read in full, and
prefer deleting a rule that stopped paying over keeping it out of politeness.
`tests/run.sh` checks the length (`learning-loop.md` → Short, and pruned).

## Licence
MIT (`LICENSE`): use, copy and change it freely, keeping the notice.
