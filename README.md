# 📚 BacBuddy

**An AI teacher for Romania's Baccalaureate exam (Bacalaureat) that grades your work step by step against the official marking schemes, gives you hints instead of answers, and never makes things up.**

🔗 **Live:** https://bacbuddy.app · Romanian and English · phone and laptop · **Pro demo code: `go`**
🎬 **Demo video (3 min, before → after):** *link coming with the Devpost submission*
🏁 Built solo. Started at **HackGlobal 2026** (November) and finished during **Checkpoint × Lineage "Unfinished Business"** (21–27 December 2026), starting from commit [`ec3795c`](https://github.com/timotei-coll/bacbuddy/commit/ec3795cca21ec79d367a1ecb71fd3615bdb5045f).
📝 **What changed this week:** see [Before → after](#before--after-21-27-december-2026) below.

---

## Why I built this

I'm an 11th-grade student in the Math & Computer Science track at Colegiul Național Petru Rareș in Piatra Neamț, Romania, so I'll take the Bac myself.

Everything you need to prepare is public: the official curriculum (*programa*), past papers (*subiecte*) and the official marking schemes (*bareme*). But they are just PDFs. Nobody marks your work step by step the way the examiner will, gives you a hint instead of the answer, or tells you which chapter is costing you points. A private tutor does, but not every student can afford one. And a normal AI chatbot is worse: it invents marking rules, hands out the answer straight away, and gets the maths wrong with full confidence.

So I built the teacher I needed: one that **only** uses the official documents, **cites the exact page**, grades like the barem and says *"I couldn't find this"* instead of guessing.

## Before → after (21–27 December 2026)

95 commits this week, about 14,700 lines of code (not counting the exam data).

| | Before (November) | After (this week) |
|---|---|---|
| Ask | answers from the official PDFs, with citations | the same, plus streaming answers, a year in the question filters the documents, and real exercises sent to the Quiz |
| Quiz, Math | only the **final answer** was checked | **full solutions graded step by step against the official barem**: typed, on a formula board, or as a **photo of your paper** (also from your phone via QR code) |
| Quiz, CS | multiple choice and short answers | **C/C++ programs compiled and run on tests** in a sandbox, a pseudocode interpreter, and exact checks for every Subject II item |
| Help | a hint button and the official answer at any time | you try first; after a miss you get an **AI hint written from the barem**; the official solution only after 2 misses or once solved |
| Levels | karate belts; score **reset every Monday** | a **tree that grows** through 7 levels; **points never reset**; each level changes the page colours **and the site's font** |
| Modes | Ask, Quiz | Ask, Quiz, **Problem of the day**, **Profesor (AI tutor)**, **Mock exam**, **Progress**, **History**, **Inbox of letters** |
| Pro | – | **BacBuddy Pro** (free for now with the code `go`) |
| New papers | added by hand | an **agent** finds, prepares and checks them, then **asks me by e-mail** |
| Languages | RO / EN interface | also **English versions of every official paper, barem and syllabus** |
| Look | dark page with tabs | a **new 3D interface**: cream and jade, a video intro, 3D mode cards, a world of its own for the Profesor |
| Hosting | a contest server that could be switched off | **my own server and domain**, HTTPS, AI through an API with spending caps |
| Privacy | – | **privacy page** (RO + EN), "Delete my data", AI providers that may not keep data |

## What it does

### 💬 Ask
- Ask anything about the Math (M_mate-info) or Computer Science (C/C++) Bac, in Romanian or English.
- Every claim has a citation like **[1]**, and every source opens the **official PDF at the exact page**.
- If the documents don't cover it, BacBuddy says so.
- The answer streams as it is written.
- Pasted exam exercises go to the Quiz instead of being solved.

### 🎯 Quiz
- Real items from the official 2024–2026 papers: **139 verified short-answer and multiple-choice items**, **180 math problems with their barem steps** (all 18 items of 10 sessions), and **49 C/C++ program items**.
- **You try first.**
  - After the first miss: an **AI hint written from the barem**, never the answer.
  - After the second miss: the step check, then the official barem.
  - Once you've seen the barem, answers are still checked but give no points. The server enforces this.
- **Full solutions graded step by step:**
  - the points for each barem step;
  - a comment on each step, written to you ("you computed…");
  - **"What to do"** to get the lost points.

  It judges ideas, not order, and accepts other correct methods. A result off by a digit or a sign is wrong.
- **Three ways to write a solution:**
  - type it;
  - use the **formula board** (`sqrt`, fractions and powers become maths, line by line);
  - upload a **photo of your paper**. You can also take it with your phone through a QR code. The reader handles crossed-out text and handwritten signs.
- **Computer Science:**
  - programs are **compiled and run on tests** (including efficiency tests) in a sandboxed C/C++ judge;
  - **estimated barem points** line by line;
  - a **model solution** checked on every test;
  - pseudocode runs in its own interpreter;
  - II.1.b, II.1.d and II.2 are checked exactly, with no AI.
- Every item is shown as an image cut from the official PDF, in Romanian or English.
- Mistakes come back after a few days (**spaced repetition**).

### ☀️ Problem of the day
- One problem a day for everyone, from the syllabus.
- With Pro, also one made from your own mistakes.
- Both are graded like the Bac, in their own screen with a chat.

### 🧑‍🏫 The Profesor (AI tutor) · Pro
- It knows everything you've done, finds your weak chapters and writes a **study plan** until the exam.
- It answers with citations from the official documents.
- It **controls the whole site**: opens exercises, starts a mock exam, switches the language, shows progress or history.
- It **creates extra training problems** on what you get wrong. A second AI solves each one independently, and it's kept only if they agree. These are clearly labelled as made by AI.
- Locked solutions stay locked.

### 📝 Mock exam · Pro
- A whole 3-hour paper, or one subject in 1 hour, against the server's clock.
- No hints, barem or Ask while it runs.
- Math solutions are photographed after you hand in.
- At the end it is graded like the Bac: points per item, tests passed, barem lines and comments on your ideas.

### 📊 Progress and 🗂 History · Pro
- **Progress:** the syllabus chapters, from weakest to strongest. It says so honestly when there isn't enough data yet.
- **History:** a 3D tunnel through everything you've solved. Turn a card over to see how it was graded, or press "Try it again".

### ✉️ Inbox, levels and motivation
- **Letters:**
  - level-ups, with a card to share;
  - records;
  - a weekly summary;
  - the Bac countdown;
  - problems due for review;
  - **AI letters from the Profesor** after a mock exam.

  Every letter follows the page language.
- **7 levels of a growing tree:** the seed, the sprout, the sapling, the young tree, the crowned tree, the blossoming tree, the golden tree. Each level has its own colours and font, and points never reset.
- **Linked devices without an account:** scan a QR code and the phone and laptop share your progress.

### ⭐ BacBuddy Pro
- Pro opens:
  - the Profesor mode;
  - mock exams;
  - the personal problem of the day;
  - Progress and History;
  - AI letters.
- For now it's free with the code **`go`**, so anyone can try it. A Pro subscription will replace the code.

### 🤖 The agent that finds new exams
1. It watches the official sites (`subiecte{year}.edu.ro`) on a schedule and downloads only new files. Each file is fingerprinted (SHA-256), so none is processed twice.
2. It **prepares everything**:
   - exercises and answers;
   - barem steps;
   - programs with tests;
   - the English translation;
   - the item cut-outs;
   - the search index.
3. It runs every check (`app/verify_all.py`), puts the package in a **waiting room** on the server and **e-mails me a report** with the PDFs attached.
4. **Nothing goes live until I press "Aprob" (Approve)** in the e-mail. Every run ends with an e-mail, even when nothing new is found.

It prepared the official 2027 sample papers end to end. A Computer Science mock exam on them, solved with the official answers, was graded 89/90 on the real judge.

### 🎨 Interface
- Cream paper, jade green and champagne gold.
- A 4-second intro: a dive from space through golden rays and clouds.
- A 3D video hero and mode cards, made with AI video.
- The Profesor mode has its own world: a gold ring that pulses while it talks, a vertical carousel, and colours that follow your level.
- A hidden formula sheet (or C++ code) appears on the margins under the mouse.
- Soft wood-and-paper sounds and a phone layout.

## How it works

1. **Ingestion** (`app/ingest.py`):
   - 42 official PDFs (curricula + 20 Math and 20 CS papers with their barems, 2024–2026) are parsed and cleaned: diacritics fixed, other school profiles filtered out, repeated headers removed.
   - The result is 316 searchable chunks.
   - Every item is also cut out as an image (`app/pdf_crops.py`).
2. **Hybrid search** (`app/rag.py`, `app/search.py`, `app/embeddings.py`):
   - the question is rewritten into the words used in official papers, and the subject is detected;
   - search combines **BM25** with **local semantic search** (`Qwen3-Embedding-0.6B` on the server, no API, no cost), merged by Reciprocal Rank Fusion.
3. **Grounded answers:** the chat model answers only from the numbered sources and cites them.
4. **Grading** (`app/grader.py`, `app/quiz.py`): an exact check comes first; an AI compares the solution with the official barem steps only where needed. The right value is never named before the barem opens.
5. **Computer Science** (`app/judge.py`, `app/pseudo.py`, `app/info_ii.py`, `app/programs_*.py`): a C/C++ judge in a separate systemd service (no network, limited memory and processes) and a pseudocode interpreter.
6. **The Profesor** (`app/tutor.py`, `static/tutor.js`, `static/prof.js`):
   - it reads your history;
   - it drives the site through action tags (`[[quiz]]`, `[[similar]]`, `[[sim]]`, `[[plan]]`, `[[lang]]`…);
   - it generates exercises with one model and verifies them with another.
7. **The agent** (`app/exam_watch.py`, `app/review.py`, `app/verify_all.py`, `app/mailer.py`, `deploy/stage.ps1`, `.claude/skills/bac-subiecte-noi`).

## How I tested it

- **A night of automatic checks with real AI, then a full walk through the site as a student**, on a phone-sized screen, in RO and EN. Every bug found was fixed, for example:
  - a locked second try;
  - a hint that didn't show;
  - the wrong chapter for an AI exercise;
  - internal codes appearing in text;
  - letters not following the language.
- **Mock exams solved with the official answers:**
  - Math scored 85/90, with one item answered wrong on purpose and graded 0/5;
  - CS on the 2027 papers scored 89/90.
- Wrong answers get partial points by the barem and a hint, never the answer.
- `app/verify_all.py` re-checks every bank answer against the barem, every barem step, every program against its tests, and the English versions.
- From the HackGlobal version:
  - I compared 4 models ([`docs/model_evaluation.md`](docs/model_evaluation.md)) and fixed retrieval bugs;
  - I fixed empty quiz answers caused by hidden reasoning;
  - I compared local and API embeddings ([`docs/search_eval_local_embeddings.md`](docs/search_eval_local_embeddings.md)).

## Tech stack

| Part | What I use |
|---|---|
| Backend | Python 3, Starlette, uvicorn (systemd service) |
| AI | Through **OpenRouter** (any OpenAI-compatible API works): DeepSeek V4.1 Flash for answers and grading, a second model for generating exercises; spending caps |
| Search | BM25 (own implementation) + local `Qwen3-Embedding-0.6B` (fastembed/ONNX), Reciprocal Rank Fusion |
| CS judge | g++ in a sandboxed systemd socket service |
| E-mail | Resend (approval mails from the agent) |
| Frontend | Plain HTML/CSS/JavaScript, KaTeX, 3D video made with Kling |
| Storage | JSON + NumPy index, SQLite; scores stay in the browser (no accounts) |
| Hosting | Own Ubuntu 24.04 server, Caddy with Let's Encrypt HTTPS, ufw + fail2ban, domain bacbuddy.app |

## Privacy

- No accounts and no passwords. Scores stay in your browser.
- The AI providers are required not to keep or train on the data.
- Solution history is kept for 12 months after last use; server logs for 14 days.
- **"Delete my data"** is one click.
- Full policy (RO + EN): https://bacbuddy.app/privacy · contact@bacbuddy.app

## Run it yourself

```bash
git clone https://github.com/timotei-coll/bacbuddy.git
cd bacbuddy
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your OpenRouter (or other OpenAI-compatible) API key
python -m app.ingest        # build the search index (first run downloads the search model)
uvicorn app.server:app --reload
# open http://127.0.0.1:8000
```

`.env` settings (full list with comments in [`.env.example`](.env.example)):
```
AI_BASE_URL=https://openrouter.ai/api/v1
AI_API_KEY=your-key
AI_MODEL=deepseek/deepseek-v4.1-flash-1017
EMBED_PROVIDER=local
```

Deploy on a fresh Ubuntu 24.04 server (4 GB RAM is enough):
```bash
# on the server, as root, once: packages, firewall, service, HTTPS (deploy.ps1 installs the judge)
bash setup.sh yourdomain.com
```
```powershell
# from your PC, for every update: sends the last commit + the prebuilt index, restarts
powershell -File deploy\deploy.ps1 -Server root@<server-ip>
```

## Project structure

```
app/
  server.py          web server and API
  ingest.py, search.py, embeddings.py, rag.py   documents, hybrid search, grounded answers
  quiz.py, grader.py, photos.py                 quiz, step-by-step grading, photo reader
  judge.py, pseudo.py, info_ii.py, programs_*.py, program_*.py   Computer Science checks
  tutor.py, letters.py, daily.py, simulare.py, pro.py, sync.py   Profesor, letters, daily problem, mock exam, Pro, linked devices
  chapters.py        syllabus chapters for Progress
  exam_watch.py, review.py, verify_all.py, mailer.py   the new-exams agent and its checks
  en_*.py, pseudo_en.py, pdf_crops.py           English versions and item cut-outs
  quiz_bank.json, barem_steps.json, programs.json      verified exercises, barem steps, program items
static/              the site: index.html + one script per mode (tutor, prof, sim, daily, history, progress, inbox, pro, sync, sound…)
data/                official Bac PDFs (Math M_mate-info, CS C/C++, curricula) and their English versions
deploy/              server setup, deploy from PC, the judge service, the agent's approval steps
docs/                model and search evaluations
```

## Limitations (being honest)

- For now only **Math M_mate-info and Computer Science (C/C++)**, sessions 2024–2026.
- Step grading of full solutions is an **AI estimate** against the official barem, so the official barem is always shown next to it.
- In the English CS PDFs some exponents lose their formatting (10⁴ shows as "104"); the Romanian originals are always one click away.
- Pro is a demo code for now, not a subscription.

## What comes next

- A **Pro subscription** instead of the code.
- On the **same structure**, more subjects and **international exams**. The parts are already general: official documents, barem steps, a checked grader, the Profesor, and the agent that finds new papers.

## Credits

- Exam materials: official curricula, papers and marking schemes from the Romanian Ministry of Education.
- Open-source libraries: pypdf, Starlette, uvicorn, requests, python-dotenv, NumPy, fastembed, KaTeX, Caddy.
- AI models: DeepSeek and Gemini through OpenRouter, Qwen3 Embedding; intro video with Kling.
- I used an AI coding assistant (Claude Code) while building this, as the contest rules allow. The idea, the product decisions, the reviews, the testing on real exam questions and the deployment are mine.

## License

MIT
