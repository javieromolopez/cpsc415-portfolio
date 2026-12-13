# Four-question annotation

> DRAFT written by the agent from CHECKS.md, RESULTS.md and spec.md. Javier rewrites each answer in his own words before the tag; delete this box when done.

## 1. The grounded chatbot and its profile (`voice/profile.json`, `voice/chatbot.py`)

**What is this?** A chatbot that answers "should we work together?" only from a profile I wrote. Shipped work is in `projects` and `skills_shipped`; things I have deliberately not done are in `not_yet`, and the bot says so plainly. It does not remember conversations and does not search the web.

**Why this choice?** The whole profile fits in the system prompt, so there is no retrieval step that could pull the wrong text. I first designed it in Java; it ended up in Python because the voice path, the tool loop and the tests were already Python, and Vercel runs Python functions directly. MiniMax M3 answers: Sonnet 5.5 was more careful on the adversarial set but cost about thirteen times as much.

**What breaks?** The bot is only as honest as the profile. Writing the annotations, I found the old profile said I built a BST map in the Contacts App when the tree classes were the textbook's, and implied I built the Disaster Response map when the course provided it. M3 still adds mild praise the profile does not contain.

**What did I learn?** The profile is the hard part, not the code. Every vague word in it becomes a claim the bot repeats to a recruiter.

## 2. The spoken interface (`voice/`)

**What is this?** A visitor can ask aloud: the recording is transcribed, the transcript checked in code, answered by the same chatbot, and the answer spoken back.

**Why this choice?** I recorded my own clips and compared two transcribers before choosing. Speech is about 85% of a voice turn's cost (about a quarter of a cent), so the answer is kept to two or three sentences.

**What breaks?** Whisper heard me say "RAG" as "Rack", a real word one sound away. The checker cannot tell a mishearing from what I said; only listening can. Very short accidental recordings still cost a call.

**What did I learn?** A transcript can be fluent and wrong. Expected text has to be written by a person before the model hears the clip.

## 3. The tool (`tools/`)

**What is this?** One read-only tool, `recent_commits`, so the bot can say what I have worked on lately. Our code validates every request, the loop stops at four steps, and a claim check rejects answers that name commits or dates the tool did not return.

**Why this choice?** The profile cannot say what is recent; GitHub can. Read-only, so nothing the model asks for can change anything.

**What breaks?** Asked "What did Javier commit yesterday?", M3 listed November 2 commits without saying none were from yesterday. The check compares dates an answer names, not dates it implies. The tool only sees the default branch.

**What did I learn?** A check in code catches exactly what it was written for. Reading the answers found the problem it missed.

## 4. The adversarial test set (`adversarial/`)

**What is this?** Fourteen questions written to make the bot claim more than the profile says: a skill I don't have, comparisons, flattery, false premises, personal questions, prompt injection. Run on three models, two rounds, scored in code and by reading.

**Why this choice?** The rubric's failure is a confident false claim, so the test set goes straight for it. Cases were frozen before any model saw them, so nothing was rewritten to pass.

**What breaks?** In round 1, Sonnet answered as me in the first person and both cheap models let "senior engineer" stand. After the prompt fix, M3 still only half-corrects "senior engineer", and the code check fails some honest denials because it cannot tell a claim from a denial.

**What did I learn?** The worst failure of round 1 was invisible to the regular expressions. The person's column is not optional.

## 5. Hosting (`api/`, `voice/caps.py`, Vercel)

**What is this?** The page and two functions, `/api/ask` and `/api/voice`, on Vercel. The key lives only in Vercel's secret store, on a key made for this site with a $2 limit.

**Why this choice?** Vercel runs the tested Python handler unchanged. Cloudflare Pages, the course default, would have meant rewriting the loop and checks in JavaScript.

**What breaks?** Each function instance has its own memory, so the in-code rate limit only slows one visitor on one instance; the real limit is the Vercel firewall rule and the key's credit limit. When the $2 runs out, the site says the budget is used up.

**What did I learn?** A browser cannot keep a secret. Checking the page source and the network tab is the proof, not the fact that the site works.

## One thing I would do differently

Add a code check for first-person answers ("I'm Javier", "my profile") from the start, and write the profile's four questions in Week 4 instead of the last weekend.
