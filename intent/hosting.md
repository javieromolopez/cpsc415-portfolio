# Intent: hosting

> Written December 13, 2026, after the work: the hosting stage went straight to `spec.md` ("November 30: hosting") and `plan.md` without its own intent file. This records the intent that spec and plan carried out; it was not written before them.

## Goal
The site, with its typed and spoken chatbot, is on a public URL that anyone can open, while the OpenRouter key stays where no visitor can reach it and no visitor can spend more than a small, fixed amount.

## Who it is for
- **Recruiters, collaborators and Prof. Kousen**, who can open a link instead of cloning the repository and running a server.
- **Me**, so that a leaked or abused key costs at most a few dollars and never touches my coursework key.

## Constraints
- A host that runs the tested Python code unchanged, on a free plan. The choice and the rejected alternative go in `spec.md`.
- The site's own OpenRouter key, with a credit limit, stored only in the host's secret store; never in the repository or the page.
- A cap on the route: message length, audio size, the site's own origin only, a rate limit per IP, a bounded number of model calls per question.
- Nothing is called deployed until the four checks pass on the live URL: page source, network, a search of the repository and its history for keys, and the browser check.

## Not in scope
- A custom domain, accounts or analytics.
- A database or conversation memory.

## Success looks like
1. The four checks pass on the live URL and are recorded in `voice/CHECKS.md`.
2. Requests that break a cap are refused before any model call, on the live site.
3. One adversarial question typed on the live site is answered correctly.

**Approved by:** Javier Romo, December 13, 2026
