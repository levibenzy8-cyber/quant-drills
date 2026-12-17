"""FastAPI backend for quant-drills.

Run:   uvicorn app.server:app --reload
Open:  http://127.0.0.1:8000

The page (web/) only shows things. Every rule (is the answer right? is the
level unlocked? what's due for review?) is decided here, in Python, so the
rules are tested and the answer never reaches the page before you commit.
"""

from __future__ import annotations

import os
import random
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.answers import is_correct, parse_answer
from app.content import bank
from app.store import UNLOCK_STREAK, Store

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("QUANT_DRILLS_DB", str(ROOT / "data" / "progress.db"))

app = FastAPI(title="quant-drills")
store = Store(DB_PATH)


def _unlocked() -> list[int]:
    return store.unlocked_levels(len(bank().levels))


def _problem_or_404(pid: str):
    p = bank().by_id(pid)
    if p is None:
        raise HTTPException(404, f"no problem {pid}")
    if p.level not in _unlocked():
        raise HTTPException(403, f"level {p.level} is locked")
    return p


# ------------------------------------------------------------------ levels

@app.get("/api/levels")
def levels():
    b = bank()
    unlocked = _unlocked()
    solved = store.solved_ids()
    out = []
    for lv in b.levels:
        probs = b.in_level(lv.number)
        out.append({
            "number": lv.number, "name": lv.name, "summary": lv.summary,
            "lesson": lv.lesson, "unlocked": lv.number in unlocked,
            "total": len(probs),
            "solved": sum(p.id in solved for p in probs),
            "streak": store.streak(lv.number),
            "best_streak": store.best_streak(lv.number),
        })
    return {"levels": out, "unlock_streak": UNLOCK_STREAK}


# ---------------------------------------------------------------- problems

@app.get("/api/problems")
def problems(level: int | None = None, difficulty: str | None = None,
             status: str | None = None, q: str | None = None):
    """The problem list. status = unsolved | solved | missed | review."""
    unlocked = set(_unlocked())
    solved = store.solved_ids()
    attempted = store.attempted_ids()
    due = set(store.due_reviews())
    out = []
    for p in bank().problems:
        if level and p.level != level:
            continue
        if difficulty and p.difficulty != difficulty:
            continue
        st = ("solved" if p.id in solved else
              "missed" if p.id in attempted else "unsolved")
        if status == "review":
            if p.id not in due:
                continue
        elif status and st != status:
            continue
        if q and q.lower() not in (p.title + " " + p.topic + " " + p.prompt).lower():
            continue
        out.append({"id": p.id, "level": p.level, "title": p.title,
                    "difficulty": p.difficulty, "topic": p.topic,
                    "status": st, "due": p.id in due,
                    "locked": p.level not in unlocked})
    return {"problems": out}


@app.get("/api/problems/{pid}")
def problem(pid: str):
    return _problem_or_404(pid).public()


@app.get("/api/problems/{pid}/hint/{n}")
def hint(pid: str, n: int):
    p = _problem_or_404(pid)
    if not 1 <= n <= len(p.hints):
        raise HTTPException(404, "no such hint")
    return {"n": n, "hint": p.hints[n - 1]}


class Attempt(BaseModel):
    restated: str = Field(min_length=3)   # say what it asks before answering
    answer: str
    hints_used: int = 0


@app.post("/api/problems/{pid}/attempt")
def attempt(pid: str, body: Attempt):
    p = _problem_or_404(pid)
    if parse_answer(body.answer) is None:
        raise HTTPException(400, "Type a number: 7, 0.25, 3/8 or 37.5%")
    before = set(_unlocked())
    ok = is_correct(body.answer, p.answer, p.tol)
    store.record_attempt(p.id, p.level, correct=ok, restated=body.restated,
                         answer=body.answer, hints_used=body.hints_used)
    newly = sorted(set(_unlocked()) - before)
    res = {"correct": ok, "streak": store.streak(p.level), "unlocked": newly}
    if ok:
        res.update(p.reveal())
    return res


class Reveal(BaseModel):
    restated: str = ""
    hints_used: int = 0


@app.post("/api/problems/{pid}/reveal")
def reveal(pid: str, body: Reveal):
    """Give up and see the solution. Counts as a miss (resets the streak)."""
    p = _problem_or_404(pid)
    store.record_attempt(p.id, p.level, correct=False, revealed=True,
                         restated=body.restated, hints_used=body.hints_used)
    return {"correct": False, "streak": 0, **p.reveal()}


@app.get("/api/pick")
def pick(level: int | None = None):
    """'Pick one for me': a due review first, else a random unsolved problem."""
    unlocked = set(_unlocked())
    due = [pid for pid in store.due_reviews()
           if (p := bank().by_id(pid)) and p.level in unlocked
           and (level is None or p.level == level)]
    if due:
        return {"id": due[0], "why": "review"}
    solved = store.solved_ids()
    pool = [p for p in bank().problems if p.level in unlocked
            and (level is None or p.level == level) and p.id not in solved]
    if not pool:
        pool = [p for p in bank().problems if p.level in unlocked
                and (level is None or p.level == level)]
    return {"id": random.choice(pool).id, "why": "new"}


# ------------------------------------------------------------------- races

class Race(BaseModel):
    mode: str = Field(pattern="^(classic|quant)$")
    score: int = Field(ge=0, le=1000)
    seconds: int = Field(ge=10, le=600)


@app.post("/api/races")
def add_race(body: Race):
    store.record_race(body.mode, body.score, body.seconds)
    best = max(r["score"] for r in store.races(body.mode))
    return {"ok": True, "best": best}


@app.get("/api/races")
def races(mode: str | None = None):
    return {"races": store.races(mode)}


# ------------------------------------------------------------------- stats

@app.get("/api/stats")
def stats():
    b = bank()
    solved = store.solved_ids()
    by_diff = {}
    for d in ("easy", "medium", "hard"):
        ps = [p for p in b.problems if p.difficulty == d]
        by_diff[d] = {"solved": sum(p.id in solved for p in ps), "total": len(ps)}

    acc = store.level_accuracy()
    levels = [{"number": lv.number, "name": lv.name,
               "right": acc.get(lv.number, {}).get("right", 0),
               "total": acc.get(lv.number, {}).get("total", 0)} for lv in b.levels]

    # Activity for the last 16 weeks, oldest first, starting on a Sunday
    # so the grid lines up in columns of 7 like GitHub's.
    today = date.today()
    start = today - timedelta(days=7 * 15 + (today.weekday() + 1) % 7)
    counts = store.activity()
    days = []
    d = start
    while d <= today:
        days.append({"day": d.isoformat(), "n": counts.get(d.isoformat(), 0)})
        d += timedelta(days=1)

    return {"solved": len(solved), "total": len(b.problems),
            "by_difficulty": by_diff, "levels": levels,
            "races": store.races(), "activity": days,
            "day_streak": store.day_streak(), "review_due": len(store.due_reviews())}


# --------------------------------------------------------------------- web

app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")


@app.get("/")
def index():
    return FileResponse(ROOT / "web" / "index.html")
