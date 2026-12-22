---
name: sdd-plan
description: Write the technical plan for an approved feature spec. Use only after spec.md status is Approved and Open questions is empty.
---
Feature: $ARGUMENTS

Project additions: `.claude/skill-additions/sdd-plan.md`, if it exists. Read
it first; where it and this file differ, it wins.

Refuse if `spec.md` status is not Approved or Open questions is non-empty —
tell me which.

1. Read `CLAUDE.md`, `specs/system.md`, `specs/$ARGUMENTS/spec.md`, and
   `map/<surface>.md` for each surface the spec names.
2. Only now open source files — and only the ones the maps point you at. If
   the map is thin or wrong for what you need, fix the map: that correction is
   part of this feature's work, not a detour.
   Before a decision rests on what a stored field means (a time is UTC, a
   status is final, an amount includes tax), read the line that writes it,
   not only its type. (the records app's 003, 2026-12-06: the plan took a stay's
   discharge time as a UTC instant from its `Date` type; the code wrote the
   save's IST clock labelled as UTC, and the title and the Encounter were
   decided again while the tasks were written.)
   Before a check on what a client sends, read the line in that client
   that fills each field the check reads, not only the request's shape.
   (the records app's 004, 2026-12-10: the plan checked that a link's clinic is its
   appointment's; web fills that field from the clinic chosen in its
   header, not the appointment's, and only the drift audit found that
   staff viewing another clinic's visits would be refused, `I37`.)
   Before a plan calls an existing method in a new way (a filter field,
   an option or a status it was not called with before), read the
   method's body, not only its name and parameters: it may set what you
   pass itself. (the clinics app's 012, 2026-12-18: the plan read a
   draft through the repository's `findOne` with a draft status in its
   filter; `findOne` set its own status after the filter, so the read
   could only find a final appointment, and the fix would have cleared
   a real bill's number. The task's child found it before any code.)
   When the client is not in the repos you can read (a mobile app, a
   partner), a plan that relies on it sending something looks for that
   something in the stored data first, and says what it found.
   (the records app's 002, found 2026-12-14: the plan had the doctor app upload each
   e-prescription's PDF after publishing; almost no stored e-prescription
   had a file, so no PDF ever reached ABDM, `I53`.)
3. Create `plan.md` from `playbook/templates/plan.md`, with the changes the
   additions' **The template** section makes. (A project that
   still keeps its own `specs/_templates/` uses that copy until it switches:
   `playbook/practices/multi-repo-sdd.md` → Keeping the playbook current.)
4. Every data-model field, enum member, decision, and module must cite an
   R-number. If you cannot cite one, either the spec is missing a requirement
   (tell me) or you are inventing scope (drop it). Where the additions name
   ADRs for a section, cite each rule the plan relies on by rule id
   (`ADR-0009.3`), and record any rule it does not follow as a row in Key
   decisions, with the reason.
5. Fill the per-surface table. If one surface has no work, say so explicitly
   rather than leaving the row blank — a silently empty row reads as an
   oversight.
6. Fill every section the template has, or write "None" with a reason
   (Translation keys and Backfill, for example). Security review is yes
   or no, never None.
7. Sort decisions by blast radius (`playbook/practices/decision-levels.md`).
   A decision affecting two or more surfaces beyond this feature belongs in
   `decisions/` as an ADR, not in the table — flag it and I will write it.
   One affecting any future project belongs in `playbook/decisions/`.
8. Any new dependency needs a one-line justification, as the constitution
   (`CLAUDE.md`) asks.
9. List risks; mark which need a `RISK_` test. Data sent to a reader
   someone else builds (a partner's parser, a national app) follows the
   standard's own example in shape. An element the example lacks, even one
   the format's validator accepts, is a risk the plan names, checked
   against that reader itself before the feature is done. (the records app's 003, 7
   Dec 2026: a care plan with a dietary-advice activity passed the NRCES
   validator with zero errors; the ABDM PHR app's parser assumed every
   activity names an outcome, as NRCES's example does, and showed a blank
   page. Only the sandbox run found it, after the review.)
   On a document database, every id a route takes from outside (a
   transaction, a reference, a token) is a risk with its own `RISK_` test:
   a query operator in its place (`{"$in": […]}`) is refused at the parser,
   and every store that reads or writes by it takes text alone. A guard
   that answers "not found" to an operator is not enough: the next branch
   may treat "not found" as "go on". (the records app's 019, 23 Dec 2026:
   the search read its ids as text, but `init` did not; an operator as the
   transaction id read as "no offer", matched the offer's OTP in the store
   and sent it to the caller's phone. Only the security review found it.)
10. Stop and show me. Do not write tasks or code.
