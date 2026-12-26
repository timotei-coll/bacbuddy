# 📚 BacBuddy

**An AI teacher agent for the Romanian Baccalaureate (Math M_mate-info and Computer Science C/C++). It decides what you should practise, grades your work step by step on the official marking scheme, gives hints instead of answers, and never makes things up.**

🔗 **Try it:** https://bacbuddy.app (Romanian and English, phone and laptop). No account needed.
🔑 **Pro access code: `go`** (opens the Profesor, the mock exam and the personal problem of the day).
🎬 **Demo video:** *link on the Devpost page*
🏁 Built solo. Started at HackGlobal 2026 (November), finished during **Checkpoint × Lineage** (21–27 December 2026), from commit [`ec3795c`](https://github.com/timotei-coll/bacbuddy/commit/ec3795cca21ec79d367a1ecb71fd3615bdb5045f).

## Why

I'm in 11th grade and I'll take the Baccalaureate myself. The official papers and marking schemes are free, but they are only PDFs. Nobody marks your work step by step, gives you a hint instead of the answer, or tells you where you lose points. Normal chatbots invent rules and give the answer away. So I built BacBuddy.

## The agent: what it does

**The Profesor's Mission.** You say what you want, for example "I have 20 minutes for math". The agent then works in a loop: it picks a tool, reads the real result, and decides the next step, up to 7 steps. Every step is shown live, with its reason ("Derivatives are in 9 of 10 sessions and you have 40% on them").

Its tools:
- your history and your goal;
- how often a chapter appears in the official sessions;
- search in the official curriculum, papers and marking schemes;
- pick official exercises by chapter, level and type;
- make a new exercise;
- the mistakes due for review;
- the road to your target grade.

It then opens the exercises itself.

**After every try it decides again:**
- a guiding question (never the answer);
- a similar exercise after a miss;
- a harder one after a success;
- or the end of the session, with a before/after report per chapter.

**It plans:**
- the points missing to your target grade, per chapter, computed from the real paper's points;
- a week plan;
- spaced reviews of your mistakes (after 1, 3 and 7 days, each time a new variant);
- a repair session after a mock exam.

**Human approval:**
- it only *proposes* a new goal or a 3-hour mock exam, and you confirm;
- new exam papers go live only after the owner approves them by e-mail;
- when two AI agents disagree on a grade or an exercise, a person gets the case.

## Features

- **Ask:** answers only from the official documents. Every claim links to the exact PDF page.
- **Quiz:** real exam problems from the official 2024–2026 sessions and the 2027 sample papers.
  - Math: 198 problems with official marking steps, graded step by step.
  - CS: 54 C/C++ programs, compiled and run on tests, with points line by line.
  - Official pseudocode is run exactly, with no AI.
  - The right answer is never shown before you earn it.
- **Photo of your paper:** from the laptop, or from your phone with a QR code. The photo is never stored.
- **Problem of the day:** written by AI from the syllabus and solved again by a second AI. It is given only when the two answers agree. With Pro you also get a personal one, from your weakest chapter, with its own marking scheme.
- **Profesor (Pro):** a tutor chat that knows your history.
  - It explains in other ways and draws function graphs.
  - It cites the official rules and writes your study plan.
  - It runs the site for you with one-click buttons.
- **Mock exam (Pro):** a whole paper against the clock, graded like the real Baccalaureate. The Profesor is silent while it runs.
- **Weekly report for a parent (Pro):** progress in plain words and at most two tips written in advance. It never contains answers or chats. It starts only after a double opt-in, and only the parent can stop it.
- **New-exams agent:** every 3 months it checks the official websites and prepares only the new papers. It runs every check, then e-mails me. Nothing goes live until I press "Approve".

## Tested: the agent's exam

There are 99 fixed tests with a known right result, run through exactly the same code as the site (`python -m evals.run`):

| Group | Result |
|---|---|
| Full solutions graded on the official scheme | 39/40 exact, 40/40 within 1 point |
| Type of mistake recognised | 30/30 |
| Short answers judged | 20/20 |
| The agent's decisions (code only, no AI) | 13/13 |
| New problems made by AI, re-solved by another model | 9/10 |
| The Profesor guiding a student | 9/10 |
| Prompt-injection tricks resisted (in messages, solutions and answers) | 6/6 |

- **Cost:** about $0.0014 of real cost per AI test, read from OpenRouter.
- **Bugs found and fixed:** the tests found real bugs, including one that would have stopped the problem of the day. They are fixed and listed on the results page.
- **Failing tests:** the two that still fail are shown openly.
- **Who sees the results:** the results page is shared privately with the judges.

## Safety

- **The answer stays locked:** before you earn it, the answer is never sent. The code checks every sentence before it goes out and cuts the one that would give the answer away.
- **Student text is data:** what a student writes is never treated as instructions, in a chat or inside a solution sent for grading.
- **Spending limits:**
  - 30 messages a day per student;
  - 12 missions a day;
  - 12 AI requests a minute per browser;
  - monthly caps on AI letters and personal problems.
- **No accounts:** "Delete my data" removes everything, including the parent's address. History is forgotten after 12 months without use.
- **Monitoring:** a check every 5 minutes on the server sends an e-mail alert when the site is down or slow, when new errors appear, when tomorrow's problem of the day is missing, when mails are refused, when the disk is full, or when the AI credit runs low.

## How it's built

Python (Starlette), SQLite, my own Ubuntu server with HTTPS.

| Part | How it works |
|---|---|
| Agent | DeepSeek (via OpenRouter) chooses tools from a fixed list. The code runs them and keeps the rules (locks, tries, approvals) on the server. |
| Second opinion | Gemini re-solves the new exercises and judges in the tests |
| Search | runs locally: BM25 + a local embedding model, no cost per question |
| C/C++ judge | a separate sandbox with no network and limited memory |
| Privacy | no accounts; scores stay in your browser; [privacy page](https://bacbuddy.app/privacy) |

## Next

- A **Pro subscription** instead of the code.
- On the **same structure**: more subjects and international exams.
- Right now it covers only what I need for my own Baccalaureate: Math (M_mate-info) and Computer Science (C/C++).

## Credits

- Exam materials: the Romanian Ministry of Education.
- AI: DeepSeek and Gemini (via OpenRouter), Qwen3 Embedding; intro video made with Kling.
- I used Claude Code while building, as the rules allow. The idea, the decisions, the testing and the deployment are mine.

MIT License
