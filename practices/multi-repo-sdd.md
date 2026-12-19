# Multi-repo SDD

When one product spans several repos — a backend, a web client, a mobile app —
the specs cannot live in any one of them without implying that repo is the
primary. It isn't, and features cross all three.

## The shape
A **spec repo** that contains specs and no code. The product repos sit inside
it as folders and are gitignored, each keeping its own history and remote.

```
product-sdd/                  ← spec repo
├── CLAUDE.md                 ← constitution
├── specs/                    ← system.md + NNN-feature/
├── decisions/                ← platform ADRs
├── map/                      ← where things live, per product repo
├── playbook/                 ← submodule: general practice
├── backend/         (ignored)
├── web/             (ignored)
└── mobile/          (ignored)
```

Why nested rather than siblings: an agent's working directory is the spec
repo, and every product path is a short relative one from there. No
cross-directory navigation, no absolute paths in tasks.

Why gitignored rather than submodules for the product repos: they move on
their own cadence, driven by their own CI and releases. Pinning them to the
spec repo would either be constantly stale or force a bump commit on every
product change. The playbook is a submodule because the opposite is true —
you *want* to know which version of the general rules governed a feature.

## Keeping the playbook current
A pin records the rules a feature ran under, and a lesson in the playbook
reaches a project only when its pin moves.
- **A pin never names an unpushed commit.** A lesson written in a
  project's `playbook/` is committed on the fetched `origin/main` and
  pushed before the project commits the pin. When the push is refused
  because `main` moved, rebase onto it, push, then pin. A series of
  lessons goes to a `lesson/<slug>` branch, merged into `main` the same
  day, and its worktree and branch are deleted once `main` holds it. A
  pin to a commit on no remote is one that no other clone can check out,
  a cloud session's among them.
- **Every pin moves when the playbook's `main` does.** After a push to
  it, run `playbook/machine/sync-projects`. It moves the pin of each
  project listed in `~/.config/sdd-playbook/projects` (the playbook's
  own checkout is listed there too, as `<folder> playbook`) and commits it,
  pushing nothing; a project whose `main` takes only pull requests gets
  a branch in a worktree of its own. It skips a project and says why
  when its `playbook/` holds a lesson on no remote, it keeps copies of
  the templates, or its checkout is on another branch or behind its
  remote. The pin's history still says which rules each commit ran under.
- **A project keeps no copy of a template.** The skills build from
  `playbook/templates/` with the project's changes from its additions
  (`skills/README.md` → A project's additions), so a moved pin carries
  every change to a template. A project that still has `specs/_templates/`
  switches once, in the commit that moves its pin: its own lines into
  the additions, the copies deleted.
- **The session start says when it lags.** `hooks/link.sh --session`
  prints a line when the pin is on no remote branch, or behind `main` as
  of the last fetch, which it refreshes in the background at most twice
  a day. It and `sync-projects` also list every branch, in the project's
  `playbook/` or the playbook's own checkout, that holds a lesson not in
  `main` on GitHub (`machine/unmerged-lessons`), until it is merged and
  pushed.

Learned 16 Dec 2026. A lesson of the health app sat in its `playbook/` on no
remote, branched from an older `main`, while that pin was 33 lessons
behind. FruitFitz's was 58 behind. Nothing had said when to push a lesson
or move a pin. On 18 Dec the pins were still 36 to 91 behind, and two
projects' template copies lacked the AI section added a month before,
though their pins had moved past it: a copy is carried by hand or not
at all. On 19 Dec six lesson branches, 15 lessons written 16–18 Dec,
were found in folders beside the playbook's checkout, merged into no
`main` and on no remote: the same-day merge was a rule nothing checked,
so the session start now lists them.

## Linking specs to code
Two-sided, because the commits live in different histories:

- Code commit, in the product repo: `feat(012/T4): add activity enum [R3,AC2]`
- Spec commit, in the spec repo: `tasks(012): tick T4`, with the resulting
  sha recorded on the task line.

The shas in `tasks.md` are the only durable link between a requirement and the
code satisfying it. A ticked task with no sha is an unverifiable claim, and
the drift audit should treat it as a finding.

## What this buys
- Specs are reviewable as a unit, across surfaces, in one place.
- A feature's history reads as one story even though its code landed in three
  repos on three branches.
- Product repos stay clean — a mobile developer cloning the app does not
  inherit the platform's spec history.

## What it costs
- Two commits per task instead of one.
- Clone instructions, because the spec repo does not bring the product repos.
- Discipline: nothing enforces the link but the process. If ticks stop
  carrying shas, the link quietly rots and you find out during an audit.

## Per-repo conventions still belong to the repo
Stack versions, lint rules, build commands, local idioms — those go in each
product repo's own `CLAUDE.md`, committed there. The spec repo holds what
spans repos. Three levels total: universal playbook, product platform, single
repo. Put each fact at the level that owns it, and no higher.
