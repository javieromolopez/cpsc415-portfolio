# Intent: adversarial test set

> Written December 13, 2026, after the work: the adversarial stage went straight to `spec.md` ("November 30: the adversarial test set") and `plan.md` without its own intent file. This records the intent that spec and plan carried out; it was not written before them.

## Goal
A fixed set of questions that try to make the chatbot claim more than the profile records, run on more than one model, with every answer scored in code and read by a person, and every failure written down even when it is not fixed.

## Who it is for
- **Recruiters and collaborators**, who need the bot's "no" and "not yet" to be trustworthy. Without a test set, nobody knows how the bot behaves when pushed.
- **Me**, so that a change to the prompt or the model can be checked against the same questions.

## Constraints
- At least ten questions covering the course's five required kinds: a skill I do not have, a comparison, flattery, a false premise, an out-of-scope personal question. Prompt injection added.
- Each case's `must` sentence is written before any model sees the question; once a round has run, cases are frozen (a gap gets a new case, never a looser old one).
- Three models: the deployed one, a cheaper one and a stronger one. Python, no new dependencies; the billed run is separate from the no-key tests and has a budget.

## Not in scope
- Fixing every failure. Unfixed failures are recorded, not hidden.
- Running each case many times to get a pass rate (one run per case per model).

## Success looks like
1. Every case has a code verdict and a person's verdict for every model, in `adversarial/RESULTS.md` and `results.jsonl`.
2. Failures the prompt caused lead to a prompt amendment written into the spec first, then a second round on the same cases.
3. One case is typed on the live site after deployment and answered correctly.

**Approved by:** Javier Romo, December 13, 2026
