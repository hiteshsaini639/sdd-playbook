# NNN — <feature name>

Status: Draft · Depends on: <system.md IDs, other features> · Ambiguity test: not run
Surfaces: <only the ones this feature actually touches>

## Goal
<One paragraph: problem, who has it, why this feature and why now.>

## User stories
- As a <actor>, I <do X> so that <outcome>.
Unhappy paths in scope: <list them explicitly>.

## Requirements (EARS)
- R1. WHEN <trigger> THE SYSTEM SHALL <response>.
- R2. IF <condition> THEN THE SYSTEM SHALL <response>.
- R3. WHILE <state> THE SYSTEM SHALL <response>.

## Data contract
<Request/response shapes, DB fields, enum members, events — the boundary,
not the internals. For a vocabulary: the full code list and what each code
means.>

## Who sees what
<For each kind of record the feature adds or shows: the roles whose grant
lets them act on it, and within the grant, which records each may reach
(the tenant's, their own, those assigned to them, their patients) and any
field hidden from some. Each limit beyond the grant has an AC in which a
user holding the grant asks for a record outside it and is refused
(`playbook/practices/permissions.md` → Scoping). "The grant alone", with
the reason, when every holder sees every record.>

## Data kept
<Each personal, health, money or secret field the feature stores or sends
on: where it may go (logs, exports, a model, another company), how long it
is kept, what ends it (soft delete, purge, anonymise), and who may export
or erase it (`playbook/practices/data-conventions.md`). "None" when the
feature keeps no such data.>

## AI
<Each step a model takes off the user's hands: what it reads, what it
returns, who accepts it, and which model (`playbook/practices/local-models.md`
for a narrow job; Claude through the seam, `ai-features.md`, for judgement),
and the eval set that judges its answers (`playbook/practices/ai-evals.md`).
"None", with the reason, when the feature has no such step.>

## Migration
<What existing rows hold today and what each maps to. "None" if greenfield.
Every legacy value must map somewhere, including misspellings and orphans.>

## Non-goals
- <Things a reasonable person might assume are included. Say no here.>

## Acceptance criteria
- AC1. Given <precondition>, when <action>, then <observable result>.
<On a product with more than one surface, at least one AC is cross-surface:
a value written on one surface and read correctly on another.>

## Open questions
- <Every question the ambiguity test raises goes here until resolved.
  Strike through, don't delete.>
