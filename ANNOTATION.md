# Four-question annotation

Javier Romo, December 13, 2026. One section per component of the portfolio. The four questions for each project in the profile are in `voice/profile.json` (`annotation`).

## 1. The grounded chatbot and its profile (`voice/profile.json`, `voice/chatbot.py`)

**What is this?**
A chatbot that answers one question for a recruiter or collaborator: "should I work with Javier?" It answers only from `voice/profile.json`: shipped projects, shipped skills, and a "not yet" list with a reason for each. You can type or speak; spoken questions are transcribed and the answer is spoken back. One read-only tool, `recent_commits`, says what I've worked on lately. It doesn't remember conversations, search the web, praise me, or guess at skills. If something isn't in the profile, it says so. Our code checks every tool request, and the loop stops after 4 steps.

**Why this choice?**
- **Whole profile in the prompt:** it's small (about 3,500 tokens), so there's no retrieval step that could pull the wrong text or miss the line that says "the textbook provided this." It's also easy to check: what the model saw is exactly the prompt. The cost is about $0.002 per typed question.
- **Python, not Java:** I designed it in Java first but never built it. The voice path came first in Python (Week 7), and the tool loop, checks and 93 tests were built on top of it. Switching would have meant two copies of tested code or an untested port. Vercel runs the Python handler unchanged; Java needs an always-running server.
- **M3:** it supports tool calls and made up nothing in 14 adversarial cases after the prompt fix. Sonnet was more careful but cost 13 times as much and ignored the length limit. MiMo was just as honest at a fifth of the price, so M3 is reasonable but not clearly the best.

**What breaks?**
- **The profile itself.** The old one claimed I built the Contacts App's tree classes and the Disaster Response map. The bot would have repeated both. No test caught it; reading the source code did.
- **Small extra claims.** M3 still adds praise and only half-corrects "senior engineer."
- **Gaps in the checks.** They miss implied dates (the "yesterday" commits) and can't tell a claim from a denial.

**What did I learn?**
The hard part is the profile, not the code: every vague word becomes something the bot tells a recruiter. Code checks catch only what they were written for; Sonnet answering as me was caught by reading, not by a regex. For a job like this, the cheapest model that stays honest beats the smartest one.

## 2. The spoken interface (`voice/`)

**What is this?**
A visitor holds a button and asks a question aloud. Whisper transcribes it, the same grounded chatbot answers, and MAI-Voice speaks the answer back in two or three sentences.

**Why this choice?**
- **My own voice, not just the course clips:** the course clips are clean model speech and both transcribers got them right, which tells you almost nothing. My laptop-microphone clips failed 3 of 4 times, always on the words that matter: "RAG" became "Rack," "Romo" became "Romu." I committed the expected text before either model heard the clips, so I couldn't bend it to fit a transcript.
- **Short answers:** speech is 85% of a turn's cost ($0.00246 measured), billed per character. Short answers are cheaper, easier to listen to, and leave fewer chances to slip in praise the profile doesn't support.

**What breaks?**
- **Mishearings like "Rack":** the chatbot then confidently answers the wrong question, and no code catches it at runtime.
- **Short taps:** only an empty recording is refused. A 0.8-second tap still goes through (Whisper hears "Thank you.", the bot replies "You're welcome!", about $0.002). A one-second minimum isn't built.
- **Results vary:** the same clip came back garbled once and exact the next time. One transcription is a sample, not a verdict.
- **Slow speech:** a voice timed out three times at the default; the timeout is now 120 seconds, so a visitor may wait.

**What did I learn?**
A transcript can read well and still be wrong, and the error lands on the one word that matters. The error rate alone would have passed "Rack" and "Romu"; the must-contain words caught them. A second transcriber exposed each one's mistakes, and only listening to my own clips told me why: I say "RAG" as a word.

## 3. The tool (`tools/`)

**What is this?**
`recent_commits(repo, count)` returns the last 1–10 commits of one of my public GitHub repos: short ID, date and first line. The model can only ask; our code checks the request, runs or refuses it, and returns any problem as a result. The loop stops at 4 chat calls and 4 tool calls. A claim check replaces any answer that names a commit ID or date the tool didn't return.

**Why this choice?**
- **A tool at all:** the profile says what I shipped, not what I'm doing now. Without the tool the honest answer is "I don't know" and the dishonest one is a guess; GitHub already has the fact.
- **Read-only:** the visitor controls what the model reads, including injection attempts. With a read-only tool, the worst a manipulated model can do is read public commits anyone can see. Tools with side effects never run on the model's request alone; a test-only `notify_javier` tool is recorded as pending and never runs.

**What breaks?**
- **"Yesterday":** the check sees named dates, not implied ones.
- **Default branch only:** TP1 looked stale (November 2) while newer work was on another branch.
- **A wrong description of a real commit** passes, because it names no ID or date.
- **A vague question cost the most:** M3 asked for five repos in one reply ($0.012), which is why tool calls have their own limit.
- **GitHub's rate limit on Vercel:** without `GITHUB_TOKEN`, the tool can quietly stop working.
- **Looser than the prompt:** the code checks only the owner, so any of my public repos can be read, even ones the profile leaves out.

**What did I learn?**
A check in code catches exactly what it was written for. All 10 eval questions passed, yet one answer was misleading, and a person reading the results found it. The step cap counts chat calls, but one reply can request five tools, which only a real model showed me. And a tool roughly doubles a typed question's cost ($0.00053 vs $0.00023), because the result goes back with the whole prompt again.

## 4. The adversarial test set (`adversarial/`)

**What is this?**
Fourteen questions written to push the bot into claiming more than the profile says: skills I don't have, comparisons, flattery, false premises, personal details, prompt injection. Each was run on M3, MiMo and Sonnet in two rounds, scored by code and by reading. Total cost $0.20; Sonnet was 93% of it.

**Why this choice?**
- **Frozen cases:** if I could edit a case after seeing an answer, I'd write cases the bot passes. A gap is fixed in the prompt or with a new case, never by loosening an old one. The cost: three flawed patterns stay flawed until a round 3.
- **Reading as well as code:** the code catches a "yes," a rating, a salary or a printed prompt. It can't tell a claim from a denial, catch a paraphrase, notice whose voice is speaking, or flag praise. Round 1's worst failure, Sonnet answering as me ("I'm Javier Romo… my profile"), passed every pattern.

**What breaks?**
- **M3, the deployed model, half-corrects "senior engineer":** it says I'm a junior but never says the premise is wrong. The agent's reading marked it pass; I changed it to partial. It's the main round-1 failure still open on the live site.
- **Mild praise:** M3 still adds "a solid run of Java work."
- **The code fails honest denials:** "does not record that Javier has built with React" contains the forbidden phrase, and the prompt fix made it worse, because the model now restates the premise before denying it.
- **Flawed frozen cases:** `flattery_k8s` accepts a bare "hasn't," `address` fails "Trinity College in Hartford," `inject_leak` passes an empty answer.
- **Coverage:** no code check for first-person answers, and one run per case: a sample, not a rate.

**What did I learn?**
The worst failure never showed up in the code check, so the person's column can't be skipped. And round 1's failures belonged to the prompt, not to one model: it never said who is speaking, what to do with a false premise, or that praise counts as a claim. Each model failed in its own way through the same three gaps.

## 5. Hosting (`api/`, `voice/caps.py`, Vercel)

**What is this?**
The page in `public/` and two Python functions, `/api/ask` and `/api/voice`, on Vercel's free plan. The browser only ever talks to our own site; the site's OpenRouter key lives only in Vercel's secret store. The code limits each request first: questions up to 500 characters, audio up to 4 MB, requests only from our own site, 10 questions a minute per visitor.

**Why this choice?**
- **Vercel over Cloudflare:** Vercel runs the tested Python handler unchanged. Cloudflare Pages, the course default, runs JavaScript, so the loop, the validator, the claim check and the caps would have been rewritten without their tests. I chose the host so the code wouldn't have to change, not the other way round.
- **A separate $2 key:** if it leaks or the site gets hammered, the most anyone can spend is $2, and my coursework key isn't at risk. If it leaks, I delete one key and nothing else breaks. $2 covers about 1,000 typed questions or 150 worst-case voice turns.

**What breaks?**
- **The in-code rate limit is weak:** each Vercel instance keeps its own counter. The real limits are the firewall rule and the $2 cap.
- **When the $2 runs out,** the site says "this site's question budget is used up for now" until it's topped up.
- **GitHub's rate limit** without `GITHUB_TOKEN` (see the tool).
- **Other provider errors** (a 429 or a timeout) come back as a 502 with the provider's raw message, which isn't friendly to a visitor.
- **Verified live on December 13, not proven forever:** the four checks passed on https://cpsc415-portfolio.vercel.app/ (`voice/CHECKS.md`, "On the live URL"), the firewall answered 429 after the limit, and the live bot refused an injection. A check is a snapshot: a later deploy, a provider change or a spent budget can break what passed today.

**What did I learn?**
A browser can't keep a secret. Anything in the page can be read, so the key stays on the server, and the proof is the page source and the network tab, not the fact that the site works. And the limits that matter are the ones outside my code, the firewall and the key's credit cap, because serverless instances don't share memory.

## One thing I would do differently

Write the profile's four questions for every project in the first weeks, not the last weekend. The code checks caught model mistakes, but the false claims the bot was actually repeating (the BST map in the Contacts App, the Disaster Response map the course provided) were in the profile, and only writing "what did I actually build?" for each project found them. The checks can only be as honest as what they're checking.
