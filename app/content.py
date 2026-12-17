"""Load the lessons and problems from content/*.toml.

The content lives in TOML files (not in code) so you can add your own
problems without touching Python. `tomllib` ships with Python 3.11+, so
there is nothing to install.

    content/levels.toml          one [[level]] per level, with its lesson
    content/problems/L1_*.toml   one [[problem]] per problem
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.answers import DEFAULT_TOL, parse_answer

CONTENT = Path(__file__).resolve().parent.parent / "content"
DIFFICULTIES = ("easy", "medium", "hard")


@dataclass(frozen=True)
class Level:
    number: int
    name: str
    summary: str
    lesson: str


@dataclass(frozen=True)
class Problem:
    id: str
    level: int
    title: str
    difficulty: str
    topic: str
    prompt: str
    asks: str          # what the question is really asking, in one line
    answer: str        # official answer, e.g. "7/16"
    hints: list[str]
    solution: str
    takeaway: str      # the reusable pattern to remember
    source: str
    tol: float = DEFAULT_TOL

    def public(self) -> dict:
        """Everything the page may see before you answer (no answer!)."""
        return {
            "id": self.id, "level": self.level, "title": self.title,
            "difficulty": self.difficulty, "topic": self.topic,
            "prompt": self.prompt, "hint_count": len(self.hints),
            "source": self.source,
        }

    def reveal(self) -> dict:
        """What the page sees after you answer or give up."""
        return {
            "answer": self.answer, "asks": self.asks,
            "solution": self.solution, "takeaway": self.takeaway,
        }


class ContentError(ValueError):
    pass


def _load_levels(root: Path) -> list[Level]:
    data = tomllib.loads((root / "levels.toml").read_text())
    levels = [Level(**lv) for lv in data["level"]]
    numbers = [lv.number for lv in levels]
    if numbers != list(range(1, len(levels) + 1)):
        raise ContentError(f"levels must be numbered 1..n in order, got {numbers}")
    return levels


def _load_problems(root: Path, n_levels: int) -> list[Problem]:
    problems: list[Problem] = []
    for path in sorted((root / "problems").glob("*.toml")):
        data = tomllib.loads(path.read_text())
        for raw in data.get("problem", []):
            p = Problem(**raw)
            where = f"{path.name}:{p.id}"
            if p.difficulty not in DIFFICULTIES:
                raise ContentError(f"{where}: bad difficulty {p.difficulty!r}")
            if not 1 <= p.level <= n_levels:
                raise ContentError(f"{where}: no level {p.level}")
            if parse_answer(p.answer) is None:
                raise ContentError(f"{where}: answer {p.answer!r} is not a number")
            if not p.hints:
                raise ContentError(f"{where}: needs at least one hint")
            problems.append(p)
    ids = [p.id for p in problems]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ContentError(f"duplicate problem ids: {sorted(dupes)}")
    return problems


@dataclass(frozen=True)
class Bank:
    levels: list[Level]
    problems: list[Problem]

    def by_id(self, pid: str) -> Problem | None:
        return next((p for p in self.problems if p.id == pid), None)

    def in_level(self, n: int) -> list[Problem]:
        return [p for p in self.problems if p.level == n]


def load_bank(root: Path = CONTENT) -> Bank:
    levels = _load_levels(root)
    return Bank(levels, _load_problems(root, len(levels)))


@lru_cache(maxsize=1)
def bank() -> Bank:
    return load_bank()
