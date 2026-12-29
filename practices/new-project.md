# Starting a new project

What a new product needs so that the practices and skills here run on it
from the first feature. The shape is `multi-repo-sdd.md`; this is the
checklist that builds it. A single-repo product follows the same steps
with one product repo.

## 1. The spec repo
```
mkdir <product>-sdd && cd <product>-sdd && git init
git submodule add <playbook remote> playbook
```
`.gitignore`: each product repo folder, and `prompts/*` with
`!prompts/README.md`. Clone the product repos inside it, as their folders.
Beside it, `<product>-files/` with its README, and a row in the machine's
index (`project-files.md`).

## 2. The files the skills expect
| Path | From |
|---|---|
| `CLAUDE.md` | `playbook/templates/constitution.md`, renamed: fill the product, the repo table and the non-negotiables that apply |
| `.claude/skill-additions/sdd-spec.md`, `sdd-plan.md`, `sdd-tasks.md` | new, only where the project's specs, plans or tasks differ from `playbook/templates/`: a **The template** section with the changes (its surfaces, a section of its own, its convention ADRs by section). No copy of a template (`skills/README.md`) |
| `specs/system.md` | new: the platform's cross-cutting requirements (`S1`…) and the feature index |
| `specs/roadmap.md` | new: the order of work and the owner's decisions (`D1`…) |
| `decisions/` | new, empty until the first platform ADR |
| `issues/README.md`, `issues/_template.md` | `playbook/templates/issues-README.md`, `issue.md` |
| `map/<surface>.md` | new, one per product repo: where things live, pointing in (`token-budgets.md`) |
| `prompts/README.md` | `playbook/templates/prompts-README.md` |
| `runbooks/local-run.md` | new when the first by-hand check is needed (`local-run-check.md`) |
| `runbooks/production-release.md` | new before the first production release: its first step the open findings, its last the record (`learning-loop.md` → Where the loop runs) |
| `CONTEXT.md` | new: the glossary, seeded with the terms the first decisions fix (`glossary.md`) |
| `work/README.md` | new: parked work, `W<n>` files (`parked-work.md`) |
| `docs/legacy/` | only when replacing a system: the tag, the feature inventory, the data traps (`rebuild-from-legacy.md`) |

Among the first decisions in `specs/roadmap.md`: where AI helps the
product's users (`ai-features.md` → Look for it in every feature), so the
first features plan the seam instead of adding it later.

If it will share a server that has the nightly backup job, its database joins
by itself. Its privacy page has to name the company that stores the copies
(`server-backups.md` → A new project).

Before the first production release, go through `production-setup.md`: the
server, backups, error mails, watchers and renewals.

Each product repo gets a **Checks** section in its own `CLAUDE.md`
(`verification-harness.md`), committed there, and a port table and one-command
start (`local-dev.md`).

## 3. The skills and the hooks
```
playbook/skills/link.sh
playbook/hooks/link.sh spec <product folder>...    # or: single <code folder>...
```
Commit the skill links and `.claude/settings.json`. The git hooks live
outside git; the session start the second line adds links them in every
clone Claude Code starts in (`machine-checks.md` → The hooks).

Then write `.claude/skill-additions/<skill>.md` only for what is the
project's own (`playbook/skills/README.md` → A project's additions). For
`sdd-feature` that is at least the machine limits: the table of machines
the project is worked on (`feature-loop.md` → Machine limits), and the build
commands with their memory caps.

## 4. What does not come along
- **The session memory.** Claude Code keeps it per project folder, so a
  new project starts without it. A lesson in it that holds for any
  project belongs here, as a practice, and the memory note goes. What is
  the machine's (accounts, paths) stays in memory or the project.
- **Another project's ADRs, ids and history.** Its rules arrive here only
  as practices or `playbook/decisions/`, made generic.
- **The tests a copied file relies on, unless you bring them.** On copying
  code from another project, search it for the names of tests and copy or
  write each in the same change: a comment that names a guard reads as proof
  that there is one. (30 Dec 2026: the school's menu file said a test kept it
  in step with its screens. The test had stayed behind in the project it came
  from, and was missed only when a screen was added.)

## Done when
`/sdd-spec <first feature>` runs to its ambiguity test without asking
where anything is.
