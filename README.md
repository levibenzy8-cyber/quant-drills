# quant-drills

A personal practice app for quant and SWE interviews: a step-by-step path of
probability and brainteaser problems, a Zetamac-style mental-math race, and
progress tracking. It runs on your own computer and is free.

Inspired by sites like Quant Blitz. Every problem and explanation here is
written from scratch. Classic public puzzles (Monty Hall, coupon collector,
two eggs) are included in original wording, with the source credited.

## What's inside

| Part | What it does |
|---|---|
| **Learn** | 6 levels in order: Counting → Probability → Conditional & Bayes → Expected value → Brainteasers → Market making & estimation. Each level has a short lesson. 3 right in a row unlocks the next level. |
| **Problem flow** | 1) restate what it asks, 2) commit an answer, 3) hints if stuck, 4) full worked solution, your restatement next to the real one, and the pattern to remember. |
| **Review** | Missed problems come back after 1, then 3, then 7 days (spaced repetition). |
| **Problems** | Filter by level, difficulty, status; search; "Pick one for me". |
| **Mental math** | Classic mode = Zetamac's default settings (120 s, + − × ÷). Quant mode = percents, fractions → decimals, decimal products, squares. |
| **Stats** | Race scores over time vs the 80 target, solved by difficulty, accuracy by level, a 16-week activity grid, a day streak. |

**120 problems** (33 easy, 59 medium, 28 hard), 20 per level.

## Setup

```bash
cd ~/code/quant-drills
python3 -m venv .venv          # private Python just for this project
source .venv/bin/activate      # use it in this terminal
pip install -r requirements.txt
pytest                          # 162 tests, about 3 seconds
uvicorn app.server:app --reload
```

Then open http://127.0.0.1:8000.

| Package | Why it's here |
|---|---|
| fastapi | the web server (same as poker-ai) |
| uvicorn | runs the FastAPI app |
| httpx | lets the tests call the API without a browser |
| pytest | runs the tests |

SQLite (progress) and `tomllib` (content files) ship with Python 3.11+. No Node,
no database server.

Your progress is saved in `data/progress.db` (ignored by git, so it stays on
your machine).

## How it's built

```
app/answers.py   parse "7/16", "0.4375", "43.75%" → a number; right within 0.2%
app/content.py   load levels + problems from content/*.toml, validate them
app/store.py     SQLite: attempts, races, review queue; streak + unlock rules
app/server.py    FastAPI endpoints; the answer never reaches the page before you commit
content/         levels.toml (lessons) + problems/L1..L6_*.toml
web/             index.html, styles.css, app.js (UI), race.js (mental-math generators)
tests/           162 tests
```

**Design choices worth being able to explain:**

- **Rules live on the server.** The page never gets the answer or solution
  until you commit or give up, so you can't peek by accident in DevTools, and
  the rules are tested in Python.
- **Content is data, not code.** Problems are TOML files. Adding a problem means
  adding one `[[problem]]` block; `app/content.py` checks it (valid
  difficulty, numeric answer, at least one hint, unique id).
- **Every answer is checked twice.** `tests/test_problem_answers.py`
  recomputes all 120 answers independently: brute-force enumeration (dice,
  cards, permutations), dynamic programming (two eggs), search (bridge
  crossing), backward induction (pirates) or simulation (Monty Hall, broken
  stick, airplane seat).
- **Answer tolerance 0.2%.** `0.333` counts for 1/3 and `0.33` doesn't, the same
  precision you'd give out loud. Fermi questions get a wider tolerance.

## Adding your own problems

Append to a file in `content/problems/`:

```toml
[[problem]]
id = "p21"                 # unique
level = 2
title = "Short name"
difficulty = "medium"      # easy | medium | hard
topic = "complement"
prompt = '''The question.'''
asks = "What it's really asking, in one line."
answer = "3/8"             # any number format
hints = ["first nudge", "bigger nudge"]
solution = '''Worked solution. **bold**, `code`, "- " bullets work.'''
takeaway = "The reusable pattern."
source = "Original"
```

Then add a line for it in `tests/test_problem_answers.py` and run `pytest`.

## Roadmap

- v2: coding drills (build a limit order book in C++ and Python against a test
  suite; needs a C++ compiler, so that comes with its own setup note).
- More problem batches per level (Green Book / Heard on the Street style topics:
  random walks, Markov chains, order statistics, options intuition).
