# Should we work together? Javier Romo's profile site

A personal site with a chatbot that answers one question from a visitor: *should we work together?* It answers only from a profile Javier wrote (`voice/profile.json`), says plainly when something is on his "not yet" list, and declines when the profile does not cover a question. You can type a question or ask it aloud.

**Live site:** https://cpsc415-portfolio.vercel.app/

CPSC 415 (AI Integration, Trinity College), Fall 2026, individual portfolio.

## What is where

| What | Where |
|---|---|
| The profile: projects with the four-question annotation, shipped skills, the "not yet" inventory | [`voice/profile.json`](voice/profile.json) |
| The grounding prompt (`SYSTEM`) and the answer step | [`voice/chatbot.py`](voice/chatbot.py) |
| The spoken interface (transcribe, check, speak) | [`voice/`](voice/) and [`voice/CHECKS.md`](voice/CHECKS.md) |
| The one tool (`recent_commits`) and its loop | [`tools/`](tools/) and [`tools/CHECKS.md`](tools/CHECKS.md) |
| The adversarial test set and its results, failures included | [`adversarial/cases.json`](adversarial/cases.json), [`adversarial/RESULTS.md`](adversarial/RESULTS.md) |
| The deployed functions and the route caps | [`api/`](api/), [`voice/caps.py`](voice/caps.py), [`vercel.json`](vercel.json), [`DEPLOY.md`](DEPLOY.md) |
| The page | [`public/index.html`](public/index.html) |
| Why: intent per stage | [`intent/`](intent/) |
| Design, language and model choices | [`spec.md`](spec.md) |
| How it was built | [`plan.md`](plan.md) and the pull requests |
| The four questions per component | [`ANNOTATION.md`](ANNOTATION.md) |
| Review policy | [`REVIEW.md`](REVIEW.md) |

## Run it locally

```
pip install -r requirements.txt pytest ruff
python -m pytest voice/tests -q        # no key needed; billed tests skip without one
python -m pytest tools/tests -q
python -m pytest adversarial/tests -q
```

To talk to it locally, put a key in the environment (never in a file in this repository) and start the server:

```
$env:OPENROUTER_API_KEY = "..."         # macOS/Linux: export OPENROUTER_API_KEY=...
python voice/server.py                   # http://localhost:8000
```

## Models

`minimax/minimax-m3` answers, chosen over `xiaomi/mimo-v2.6-flash` and `anthropic/claude-sonnet-5.5` on the adversarial set (`adversarial/RESULTS.md`). Speech-to-text and text-to-speech run through OpenRouter (`voice/CHECKS.md`). The deployed site has its own OpenRouter key with a $2 credit limit, stored only in Vercel's secret store.
