# NNN — Fix: <what is wrong, in a line>

<A fix's spec, plan and tasks in one file, saved as
`specs/NNN-<slug>/tasks.md`, so the commit check and the skills read it as
any feature's tasks (`playbook/practices/spec-driven-development.md` → The
size of a change). It fits a change that needs no new requirement, no
schema or contract change, and at most three tasks. Anything bigger is a
feature. Delete this note.>

Status: Draft · Fixes: <I-ids, or the dependency, build or CI change> · Surfaces: <only those it touches>

## What is wrong
<What happens, where, since when, and how it was seen. The issue holds the
detail: cite it, don't restate it.>

## Cause
<What in the code makes it happen, with file and line: read, not guessed.>

## Change
- R1. <The requirement this restores or tightens, in EARS form. Cite the
  feature requirement it restores (`012/R4`) where there is one.>
- AC1. Given <precondition>, when <action>, then <observable result>.
Not changing: <what a reader might expect the fix to touch, and it won't>
Security review: <yes or no, as the plan template's section says>

## Tasks
- [ ] **T1 — <title>** (R1, AC1)
  Surfaces: <the surfaces this task touches>
  <What to do, 1–3 lines.>
  Read: `<exact file list — this is the agent's whole budget>`
  Verify: `<command>` → <the AC test, red before the change, green after>
  Commit: `fix(NNN/T1): <msg> [R1,AC1,I<n>]`
  Shas: <filled in when ticked — one per repo touched>

## Done
The AC test green, and red without the change · the diff touches only what
Change names · the issue marked Fixed with the sha · the review after the
last task read the diff against this file.
