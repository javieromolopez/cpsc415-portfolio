# Deploying the site (Vercel)

**Done December 13, 2026:** live at https://cpsc415-portfolio.vercel.app/, checks recorded in `voice/CHECKS.md` ("On the live URL"). The steps below are kept as the record and for redeploying.

Everything in the repository is ready (spec "November 30: hosting"). These steps need Javier's own accounts, so the agent stopped here. Do them in order. **Never paste the key into a file, a commit, a chat, or a terminal command that is saved in shell history.**

## 1. Merge order
1. ~~Review and merge PR #1 (adversarial tests).~~ Done December 13 (merge commit `c56c04d`).
2. ~~Rebase `feature/deploy` on `main`.~~ Done December 13; the prompt amendment is in `voice/chatbot.py`, where `SYSTEM` now lives.
3. ~~Review and merge the deploy PR.~~ Done December 13 (PR #2, merge commit `039d3d3`). Production deploys from `main`.

## 2. A key for this site only (OpenRouter)
1. Open https://openrouter.ai/settings/keys → **Create Key**.
2. Name: `portfolio-site`. **Credit limit: `2`** ($2; the spec's reason: about 160 worst-case voice turns or about 1,000 typed questions).
3. Copy the key once. Do not reuse your coursework key.

## 3. The Vercel project
1. Sign in at https://vercel.com with GitHub (Hobby plan, free).
2. **Add New → Project →** import `javieromolopez/cpsc415-portfolio`.
3. Framework preset: **Other**. Root directory: the repository root. Leave the build and output settings empty: `public/` is served as the site, and `api/ask.py` and `api/voice.py` become the functions.
4. Before the first deploy, open **Environment Variables**:
   - Key `OPENROUTER_API_KEY`, value = the key from step 2, marked **Sensitive**, environments **Production** (and **Preview** if you want to test a branch).
   - Optional: `CHAT_MODEL` is not needed; the default is `minimax/minimax-m3`.
   - Recommended: `GITHUB_TOKEN`, marked **Sensitive**. Without it GitHub allows 60 requests an hour per address, and Vercel functions share addresses, so `recent_commits` can quietly stop working. Create it at https://github.com/settings/personal-access-tokens → **Fine-grained token**, repository access **Public repositories (read-only)**, no other permissions, expiry 30–90 days.
5. **Deploy.** Note the production URL (for example `https://cpsc415-portfolio.vercel.app`).

## 4. The rate limit (Vercel Firewall)
1. Project → **Firewall → Configure → New Rule**.
2. Name `api-rate-limit`. If: **Request Path** *starts with* `/api/`. Then: **Rate Limit**, fixed window **60 s**, **10 requests**, keyed on **IP**, action **Deny (429)**.
3. **Save** and **Publish**. (Hobby allows one rate-limit rule per project.)

## 5. Tell the agent the URL
Send the production URL. The agent then runs the four checks and records them in `voice/CHECKS.md` ("Deployed"):
1. Page source of the live URL: no key, no model name.
2. Network: asking one question sends one request to the site's own `/api/ask`, with no `Authorization` header and nothing to `openrouter.ai`.
3. `grep` of the repository and `git log -p` for `sk-or-v1-…`: nothing (already done before the pull request; repeated on the merged `main`).
4. `URL=https://<site> python -m pytest voice/test_browser.py`: passes against the live site.
Plus one adversarial case typed on the live site (spec behavior 35).

## If something goes wrong
- **`ImportError` in the function log** (Project → Logs): `includeFiles` in `vercel.json` did not bundle `voice/` or `tools/`. Fix the glob, not the code.
- **"this site's question budget is used up for now"**: the $2 limit is spent. Raise it on OpenRouter or wait; nothing else is billed.
- **The key shows up anywhere public**: delete it on OpenRouter at once, create a new one, and replace the Vercel secret. A key in any commit counts as leaked.
