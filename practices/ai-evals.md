# AI evals

A stand-in at the seam proves the app handles an answer
(`ai-features.md` → Tests). It says nothing about whether the model's
answers are any good. An eval set does. Read this when a spec names an AI
step, and before its model or its prompt changes. [1]

## The set
- **One set per AI step**, versioned beside the feature's tests
  (`evals/<step>/`). A case is a file: the input, and what its answer
  must have.
- **Properties, not exact answers.** A model words things its own way,
  so a case checks what must hold: the right fields read from a bill, no
  item invented, a refusal where one is due, the reply in the user's
  language, a length the screen can show.
- **Three kinds of input.** Ordinary ones, from real use where the people
  in them agreed, with their personal data taken out. Edge cases: a
  blurred photo, an empty note, two languages in one message. Attempts to
  misuse it: an instruction hidden in a document, a request outside the
  step's job.
- **Start small and grow from failures.** A case for each kind of input
  the spec names. Every answer a person rejects or reports becomes a
  case, as a bug becomes a test.

## When it runs
- **Before a model or a prompt changes**, against the real model, the old
  and the new side by side. The task's Verify records both scores. A case
  that passed and now fails is a regression: the change waits, or the
  task says why it is worth it.
- **Never in the commit check.** It calls the real model, so it costs
  time and, on a paid model, money. It runs by hand, as a task's Verify
  or on a schedule.
- A local model's set runs on the machine, at no cost. The rule is the
  same.

## After release
Count the step's failure kinds (`ai-features.md`) and how often people
reject or rewrite its answers. A rise is read like a failing case: find
the inputs and add them to the set.

## Where these rules came from
1. An outside review of the playbook (16 Dec 2026): stand-in tests were
   the only check on the AI steps' answers, so a model or a prompt could
   change with nothing to say whether the answers got worse.
