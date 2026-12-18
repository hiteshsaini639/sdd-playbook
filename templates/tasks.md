# NNN — Tasks

Rule: one task per session. Each ends with its verify command green and a
commit in every repo it touched.

Slices are vertical. A task that changes a contract carries its clients with
it, or the next task does — never a whole surface at a time.

- [ ] **T1 — <title>** (<R/D/AC ids>)
  Surfaces: <the surfaces this task touches>
  <What to do, 1–3 lines.>
  Read: `<exact file list — this is the agent's whole budget>`
  Verify: `<command>` → <expected>
  Commit: `<type>(NNN/T1): <msg> [<ids>]`
  Shas: <filled in when ticked — one per repo touched>

## Ordering rules
- T1 is the enum/schema change if there is one.
- T2 is the failing AC tests.
- The backfill task comes before any task that assumes coded values.
- The last task is always the drift audit.
- Usually 6–15 tasks: fewer may be too coarse, more may want a split.
  Another count says why in a line under this list. A fix has 1–3, in its
  own one-file form (`playbook/templates/fix.md`).

## Definition of done
All AC and `RISK_` tests green · no test that is neither an AC's nor a plan
risk's · every legacy row backfilled ·
spec and test commits precede feature commits · system.md feature index
updated · map/ updated if the working areas moved · the review after the
last task run, each finding fixed or filed.
