# Project conventions

## What this repository is
An AI-enabled personal profile site featuring a chatbot that answers whether visitors should work together with me, grounded strictly in a structured JSON profile (`voice/profile.json`). Typed and spoken questions, one read-only tool, an adversarial test set, deployed on Vercel.

## Commands
```text
# install
pip install -r requirements.txt pytest ruff
# test (no key, free; billed evals skip when OPENROUTER_API_KEY is unset)
python -m pytest voice/tests -q
python -m pytest tools/tests -q
python -m pytest adversarial/tests -q
# lint
ruff check voice tools adversarial api
# run locally (needs OPENROUTER_API_KEY in the environment)
python voice/server.py          # http://localhost:8000
# browser check against a URL
URL=https://<site> python -m pytest voice/test_browser.py
```
Run the three test folders separately: `voice/tests` and `tools/tests` both contain a `test_eval.py`, and one pytest run over both fails at collection.

## Conventions
- Language: Python 3.10+ (Vercel runs 3.12). The Java design in the first part of `spec.md` was never built; see "December 13: language change". Dependencies are in `requirements.txt` (`openrouter`); add nothing else unless explicitly approved.
- Tests live next to the code they test, in `voice/tests/`, `tools/tests/` and `adversarial/tests/`, named `test_*.py`. Billed evals are separate tests that skip without a key and stop at a budget.
- Branch and PR naming. Branches use feature/<short-name> (e.g., feature/profile-schema). PRs use imperative verbs (e.g., 'Add adversarial test set').

## Working rules
- Write or update `intent/` and `spec.md` before code. Get `plan.md` approved before implementing.
- One feature per branch and pull request, reviewed against `REVIEW.md` by a separate agent; Javier merges. Never push to `main` directly.
- Never commit `.env`, `.env.local`, `.vercel/` or `.claude/settings.local.json`. The deployed site's key lives only in Vercel's secret store.
- The model never runs anything. Every tool request is validated and run (or refused) by our code; every problem goes back to the model as a result, not an exception. Tools with side effects are never run on the model's request alone. The loop has a step cap (4).
- No model call inside a test that runs without a key; the billed evals are separate and skipped when OPENROUTER_API_KEY is unset. Unset the key before running the suites to avoid billing.
- Transcription and speech calls are billed: one transcription per clip, one speech call per answer, never a model call inside a loop of tests. Fixture clips are WAV; expected.json is written by a person before the model hears it.
- The spoken answer is the chatbot's answer: the refuse-to-fabricate rule applies to what is said aloud exactly as to what is typed.
- The adversarial cases in `adversarial/cases.json` are frozen once a round has run: a gap is fixed by adding a new case, never by loosening an old one.

## Common mistakes
- Do not write code before approval.
- The chatbot must never hallucinate expertise; distinguish shipped work from aspirational learning strictly. The profile is a record of shipped work; aspirational items go in `not_yet`.
- Handle API and JSON errors gracefully (fail fast on malformed JSON and clearly surface 403 Key Limit errors).
- Format Markdown tables perfectly using valid separator rows (`|---|---|`) to prevent GitHub rendering failures.
