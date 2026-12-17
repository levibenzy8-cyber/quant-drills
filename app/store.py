"""Your progress, saved in a SQLite file (data/progress.db).

SQLite is a whole database in one file. It ships inside Python
(`import sqlite3`), so there is no server and nothing to install.

Three tables:
    attempts  every answer you commit (and every "show solution")
    races     every mental-math race score
    review    problems you missed, with the date each one comes back

The learning rules live here too:
    * A level unlocks once you get 3 right IN A ROW in the level before it.
      A wrong answer or a "show solution" resets the streak to 0.
    * A miss goes into review. It comes back after 1 day. Each time you get
      it right it comes back later (1 -> 3 -> 7 days), then it graduates.
"""

from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

UNLOCK_STREAK = 3
REVIEW_GAPS = [1, 3, 7]   # days until the next review, by box

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id          INTEGER PRIMARY KEY,
    problem_id  TEXT NOT NULL,
    level       INTEGER NOT NULL,
    restated    TEXT NOT NULL DEFAULT '',
    answer      TEXT NOT NULL DEFAULT '',
    correct     INTEGER NOT NULL,          -- 1 right, 0 wrong
    revealed    INTEGER NOT NULL DEFAULT 0, -- 1 = pressed "show solution"
    hints_used  INTEGER NOT NULL DEFAULT 0,
    day         TEXT NOT NULL,             -- YYYY-MM-DD
    ts          TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS races (
    id        INTEGER PRIMARY KEY,
    mode      TEXT NOT NULL,               -- 'classic' or 'quant'
    score     INTEGER NOT NULL,
    seconds   INTEGER NOT NULL,
    day       TEXT NOT NULL,
    ts        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review (
    problem_id  TEXT PRIMARY KEY,
    box         INTEGER NOT NULL,          -- 0, 1, 2 -> index into REVIEW_GAPS
    due         TEXT NOT NULL              -- YYYY-MM-DD
);
"""


class Store:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # ------------------------------------------------------------ attempts

    def record_attempt(self, problem_id: str, level: int, *, correct: bool,
                       restated: str = "", answer: str = "", hints_used: int = 0,
                       revealed: bool = False, today: date | None = None) -> None:
        today = today or date.today()
        self.db.execute(
            "INSERT INTO attempts (problem_id, level, restated, answer, correct,"
            " revealed, hints_used, day, ts) VALUES (?,?,?,?,?,?,?,?,?)",
            (problem_id, level, restated, answer, int(correct), int(revealed),
             hints_used, today.isoformat(), datetime.now().isoformat(timespec="seconds")),
        )
        self._update_review(problem_id, correct, today)
        self.db.commit()

    def _update_review(self, problem_id: str, correct: bool, today: date) -> None:
        row = self.db.execute("SELECT box, due FROM review WHERE problem_id=?",
                              (problem_id,)).fetchone()
        if not correct:
            # Missed (or gave up): back to box 0, see it again tomorrow.
            self.db.execute(
                "INSERT INTO review (problem_id, box, due) VALUES (?,0,?)"
                " ON CONFLICT(problem_id) DO UPDATE SET box=0, due=excluded.due",
                (problem_id, (today + timedelta(days=REVIEW_GAPS[0])).isoformat()),
            )
        elif row is not None and row["due"] <= today.isoformat():
            box = row["box"] + 1
            if box >= len(REVIEW_GAPS):
                self.db.execute("DELETE FROM review WHERE problem_id=?", (problem_id,))
            else:
                due = today + timedelta(days=REVIEW_GAPS[box])
                self.db.execute("UPDATE review SET box=?, due=? WHERE problem_id=?",
                                (box, due.isoformat(), problem_id))

    def due_reviews(self, today: date | None = None) -> list[str]:
        today = today or date.today()
        rows = self.db.execute(
            "SELECT problem_id FROM review WHERE due <= ? ORDER BY due, problem_id",
            (today.isoformat(),)).fetchall()
        return [r["problem_id"] for r in rows]

    def review_count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM review").fetchone()[0]

    def _results(self, level: int) -> list[bool]:
        rows = self.db.execute(
            "SELECT correct FROM attempts WHERE level=? ORDER BY id", (level,)).fetchall()
        return [bool(r["correct"]) for r in rows]

    def streak(self, level: int) -> int:
        """Right answers in a row, counting back from your latest attempt."""
        n = 0
        for ok in reversed(self._results(level)):
            if not ok:
                break
            n += 1
        return n

    def best_streak(self, level: int) -> int:
        best = run = 0
        for ok in self._results(level):
            run = run + 1 if ok else 0
            best = max(best, run)
        return best

    def unlocked_levels(self, n_levels: int) -> list[int]:
        """Level 1 is always open. Level k+1 opens after a 3-streak in level k."""
        open_ = [1]
        for k in range(1, n_levels):
            if self.best_streak(k) >= UNLOCK_STREAK:
                open_.append(k + 1)
            else:
                break
        return open_

    def solved_ids(self) -> set[str]:
        rows = self.db.execute(
            "SELECT DISTINCT problem_id FROM attempts WHERE correct=1").fetchall()
        return {r["problem_id"] for r in rows}

    def attempted_ids(self) -> set[str]:
        rows = self.db.execute("SELECT DISTINCT problem_id FROM attempts").fetchall()
        return {r["problem_id"] for r in rows}

    def level_accuracy(self) -> dict[int, dict]:
        rows = self.db.execute(
            "SELECT level, SUM(correct) AS right, COUNT(*) AS total"
            " FROM attempts GROUP BY level").fetchall()
        return {r["level"]: {"right": r["right"], "total": r["total"]} for r in rows}

    # --------------------------------------------------------------- races

    def record_race(self, mode: str, score: int, seconds: int,
                    today: date | None = None) -> None:
        today = today or date.today()
        self.db.execute(
            "INSERT INTO races (mode, score, seconds, day, ts) VALUES (?,?,?,?,?)",
            (mode, score, seconds, today.isoformat(),
             datetime.now().isoformat(timespec="seconds")),
        )
        self.db.commit()

    def races(self, mode: str | None = None) -> list[dict]:
        if mode:
            rows = self.db.execute(
                "SELECT * FROM races WHERE mode=? ORDER BY id", (mode,)).fetchall()
        else:
            rows = self.db.execute("SELECT * FROM races ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------ activity

    def activity(self) -> Counter:
        """How many things you did on each day (attempts + races)."""
        counts: Counter = Counter()
        for table in ("attempts", "races"):
            for r in self.db.execute(f"SELECT day, COUNT(*) AS n FROM {table} GROUP BY day"):
                counts[r["day"]] += r["n"]
        return counts

    def day_streak(self, today: date | None = None) -> int:
        """Days in a row with any practice, ending today (or yesterday,
        so the streak doesn't look broken before you've practiced today)."""
        today = today or date.today()
        active = set(self.activity())
        d = today if today.isoformat() in active else today - timedelta(days=1)
        n = 0
        while d.isoformat() in active:
            n += 1
            d -= timedelta(days=1)
        return n
