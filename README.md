# 📚 BacBuddy

**An AI teacher for the Romanian Baccalaureate (Bac). It grades your work step by step like the official marking scheme, gives hints instead of answers, and never makes things up.**

🔗 **Try it:** https://bacbuddy.app (Romanian and English, phone and laptop) · **Pro code: `go`**
🎬 **Demo video:** *link on the Devpost page*
🏁 Built solo. Started at HackGlobal 2026 (November), finished during **Checkpoint × Lineage** (21–27 December 2026), from commit [`ec3795c`](https://github.com/timotei-coll/bacbuddy/commit/ec3795cca21ec79d367a1ecb71fd3615bdb5045f).

## Why

I'm in 11th grade and I'll take the Bac myself. The official papers and marking schemes are free, but they are just PDFs. Nobody marks your work step by step, gives you a hint instead of the answer, or tells you where you lose points. Normal chatbots invent rules and give the answer away. So I built BacBuddy.

## Before → after (this week)

| | Before (November) | After |
|---|---|---|
| Math quiz | checked only the final answer | **grades the full solution step by step** against the official marking scheme; type it, write it on a formula board, or **send a photo** of your paper (also from your phone) |
| CS quiz | multiple choice only | **C/C++ programs compiled and run on tests**, points line by line |
| Help | answer shown any time | you try first, then an **AI hint**, then the official solution |
| Levels | karate belts, reset every Monday | a **growing tree**, 7 levels, points never reset; each level changes the colours and the **font** of the site |
| New modes | Ask, Quiz | **Problem of the day, Profesor (AI tutor), Mock exam, Progress, History, Letters** |
| Pro | – | **BacBuddy Pro**, free for now with the code `go` |
| New papers | added by hand | an **agent** finds and prepares them, then asks me by e-mail |
| English | interface only | also **every official paper and marking scheme** |
| Look | dark page with tabs | **new 3D interface** |
| Server | contest server | **my own server and domain**, privacy page, "Delete my data" |

95 commits, about 14,700 lines of code this week.

## Features

- **Ask:** answers only from the official documents. Every claim links to the exact PDF page.
- **Quiz:** real exam problems from 2024–2026.
  - Math: 180 problems with official marking steps.
  - CS: 49 programs with tests.
  - The right answer is never shown before you earn it.
- **Problem of the day:** one for everyone; with Pro, one made from your mistakes.
- **Profesor (Pro):** an AI tutor that knows your history.
  - It finds your weak chapters and plans your time.
  - It can **control the whole site** for you.
  - It **creates extra practice problems**. A second AI checks each one.
- **Mock exam (Pro):** a whole paper against the clock, graded like the real Bac.
- **Progress and History (Pro):** your weakest chapters, and a 3D tunnel of everything you solved.
- **Letters:** levels, records, reminders, and letters from the Profesor.
- **New-exams agent:**
  - it checks the official websites and downloads only new papers;
  - it prepares and checks everything, then e-mails me;
  - **nothing goes live until I press "Approve".**
  - It already prepared the official 2027 sample papers.

## Tested

- A Math mock exam with one wrong item on purpose: **85/90**. The wrong item got 0/5.
- A CS mock exam on the 2027 papers: **89/90**.
- A night of automatic checks with real AI, then a full walk through the site as a student, in both languages. Every bug found was fixed.

## How it's built

Python (Starlette), SQLite, my own Ubuntu server with HTTPS.

| Part | How it works |
|---|---|
| Search | runs locally: BM25 + a local embedding model, no cost per question |
| AI | through OpenRouter, with spending caps |
| C/C++ judge | a sandbox with no network and limited memory |
| Privacy | no accounts; scores stay in your browser; AI providers may not keep the data; [privacy page](https://bacbuddy.app/privacy) |

**Run it:**
```bash
git clone https://github.com/timotei-coll/bacbuddy.git && cd bacbuddy
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your OpenRouter API key
python -m app.ingest            # build the search index
uvicorn app.server:app --reload # open http://127.0.0.1:8000
```

## Next

- A **Pro subscription** instead of the code.
- On the **same structure**: more subjects and international exams.
- Right now it covers only what I need for my own Bac: Math (M_mate-info) and Computer Science (C/C++).

## Credits

- Exam materials: the Romanian Ministry of Education.
- AI: DeepSeek and Gemini (via OpenRouter), Qwen3 Embedding; intro video made with Kling.
- I used Claude Code while building, as the rules allow. The idea, the decisions, the testing and the deployment are mine.

MIT License
