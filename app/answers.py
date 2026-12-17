"""Turn whatever you typed into a number, and decide if it is right.

You can type an answer the way you'd say it in an interview:
    7        integer
    0.4375   decimal
    7/16     fraction
    43.75%   percent
    -1/18    negative fraction
    1,000    commas are ignored

Everything becomes a float, then we compare with a small tolerance so
that 0.333 counts for 1/3 but 0.33 does not (you should give about three
significant figures, the same as you would out loud).
"""

from __future__ import annotations

import re
from fractions import Fraction

# Relative tolerance: 0.2%. 0.333 vs 1/3 is off by 0.1% -> right.
# 0.33 vs 1/3 is off by 1% -> wrong. Fermi problems override this.
DEFAULT_TOL = 0.002

_NUMBER = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")


def parse_answer(text: str) -> float | None:
    """Return the number `text` means, or None if it isn't a number."""
    if text is None:
        return None
    s = text.strip().replace(",", "").replace(" ", "").replace("$", "")
    if not s:
        return None

    percent = s.endswith("%")
    if percent:
        s = s[:-1]

    try:
        if "/" in s:
            top, bottom = s.split("/", 1)
            if not (_NUMBER.match(top) and _NUMBER.match(bottom)):
                return None
            value = float(Fraction(top) / Fraction(bottom))
        elif _NUMBER.match(s):
            value = float(s)
        else:
            return None
    except (ValueError, ZeroDivisionError):
        return None

    return value / 100 if percent else value


def is_correct(typed: str, answer: str, tol: float = DEFAULT_TOL) -> bool:
    """True if `typed` is within `tol` (relative) of the official `answer`."""
    got = parse_answer(typed)
    want = parse_answer(answer)
    if got is None or want is None:
        return False
    if want == 0:
        return abs(got) < 1e-9
    return abs(got - want) <= tol * abs(want)
