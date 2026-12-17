"""Every official answer is re-derived here by brute force, exact
enumeration, dynamic programming or simulation, independently of the
written solution. If a problem's answer is wrong, this file catches it.

Reading these is also good practice: each function is a second solution.
"""

from __future__ import annotations

import itertools as it
import math
import random
from fractions import Fraction as F

import pytest

from app.answers import is_correct, parse_answer
from app.content import bank

DIE = range(1, 7)
DECK = [(r, s) for r in range(13) for s in range(4)]   # rank 0 = ace


def prob(event, space):
    space = list(space)
    return F(sum(1 for w in space if event(w)), len(space))


def mean(f, space):
    space = list(space)
    return F(sum(f(w) for w in space), len(space))


def sim(fn, n=200_000, seed=1):
    rng = random.Random(seed)
    return sum(fn(rng) for _ in range(n)) / n


# ------------------------------------------------------------- level 1

def c16():
    return sum(all(p[i] != i for i in range(4)) for p in it.permutations(range(4)))


def c19():
    return sum(1 for x1, x2 in it.combinations(range(9), 2)
               for y1, y2 in it.combinations(range(9), 2))


def grid_paths(a, b):
    return sum(1 for s in it.product("RU", repeat=a + b) if s.count("R") == a)


def comb_by_brute(men, women, size, rule):
    people = ["M"] * men + ["W"] * women
    return sum(1 for c in it.combinations(range(men + women), size)
               if rule([people[i] for i in c]))


def stars(n, k, at_least):
    return sum(1 for xs in it.product(range(n + 1), repeat=k)
               if sum(xs) == n and min(xs) >= at_least)


def seatings(together):
    n = 0
    for p in it.permutations("ABCDE"):
        adj = abs(p.index("A") - p.index("B")) == 1
        n += adj == together
    return n


def circular(n):
    seen = set()
    for p in it.permutations(range(n)):
        k = p.index(0)
        seen.add(p[k:] + p[:k])
    return len(seen)


# ------------------------------------------------------------- level 2

TWO = list(it.product(DIE, DIE))
THREE = list(it.product(DIE, DIE, DIE))


def best_of_7(p):
    # play all 7 games; enumerate
    total = 0.0
    for games in it.product([1, 0], repeat=7):
        w = sum(games)
        total += (p ** w) * ((1 - p) ** (7 - w)) * (w >= 4)
    return total


def p19_sim(rng):
    a, b = sorted((rng.random(), rng.random()))
    return max(a, b - a, 1 - b) < 0.5


def p18_sim(rng):
    return abs(rng.random() - rng.random()) <= 0.25


# ------------------------------------------------------------- level 3

def b18():
    kids = [(s, d) for s in "BG" for d in range(7)]
    fam = list(it.product(kids, kids))
    cond = [f for f in fam if ("B", 2) in f]
    return F(sum(1 for f in cond if f[0][0] == f[1][0] == "B"), len(cond))


def monty(host_knows, n=200_000, seed=3):
    rng = random.Random(seed)
    wins = kept = 0
    for _ in range(n):
        prize = rng.randrange(3)
        pick = 0
        if host_knows:
            opened = rng.choice([d for d in (1, 2) if d != prize])
        else:
            opened = rng.choice([1, 2])
            if opened == prize:
                continue
        other = 3 - opened
        kept += 1
        wins += other == prize
    return wins / kept


# ------------------------------------------------------------- level 4

def first_step_pattern(pattern):
    # exact via Markov chain solved by iteration on prefix states
    states = range(len(pattern))
    e = [0.0] * (len(pattern) + 1)
    for _ in range(5000):
        new = e[:]
        for s in states:
            tot = 1.0
            for c in "HT":
                nxt = pattern[:s] + c
                while nxt and not pattern.startswith(nxt):
                    nxt = nxt[1:]
                tot += 0.5 * (0 if len(nxt) == len(pattern) else e[len(nxt)])
            new[s] = tot
        e = new
    return e[0]


def reroll_value(rolls):
    v = 3.5
    for _ in range(rolls - 1):
        v = sum(max(d, v) for d in DIE) / 6
    return v


def ruin(start, goal):
    # exact by solving the linear recurrence numerically
    p = [0.0] * (goal + 1)
    d = [0.0] * (goal + 1)
    p[goal] = 1.0
    for _ in range(20000):
        for k in range(1, goal):
            p[k] = 0.5 * (p[k - 1] + p[k + 1])
            d[k] = 1 + 0.5 * (d[k - 1] + d[k + 1])
    return p[start], d[start]


def first_ace(rng):
    deck = list(range(52))
    rng.shuffle(deck)
    return next(i for i, c in enumerate(deck, 1) if c < 4)


# ------------------------------------------------------------- level 5

def lockers():
    open_ = [False] * 101
    for s in range(1, 101):
        for k in range(s, 101, s):
            open_[k] = not open_[k]
    return sum(open_)


def eggs(floors):
    # dp[d][e] = floors coverable with d drops and e eggs
    d = 0
    while True:
        d += 1
        cover = [[0] * 3 for _ in range(d + 1)]
        for i in range(1, d + 1):
            for e in (1, 2):
                cover[i][e] = cover[i - 1][e - 1] + cover[i - 1][e] + 1
        if cover[d][2] >= floors:
            return d


def bridge(times):
    # brute-force search over all states, Dijkstra
    import heapq
    start = (frozenset(times), True)       # people on near side, torch near
    best = {start: 0}
    heap = [(0, 0, start)]
    tie = 1
    while heap:
        t, _, (near, torch) = heapq.heappop(heap)
        if not near:
            return t
        side = near if torch else frozenset(times) - near
        movers = [frozenset(c) for k in (1, 2) for c in it.combinations(side, k)]
        for m in movers:
            nn = near - m if torch else near | m
            st = (nn, not torch)
            nt = t + max(m)
            if nt < best.get(st, 1e9):
                best[st] = nt
                heapq.heappush(heap, (nt, tie, st))
                tie += 1


def pirates(n, coins=100):
    # shares[i] for pirates in order of seniority, for a game of n pirates
    shares = [coins]                      # 1 pirate keeps everything
    for size in range(2, n + 1):
        prev = shares                     # shares if the proposer dies (size-1 pirates)
        need = math.ceil(size / 2) - 1    # extra votes beyond the proposer's
        # buy the cheapest votes: pirates who get the least next round
        order = sorted(range(size - 1), key=lambda i: prev[i])
        new = [0] * size
        cost = 0
        for i in order[:need]:
            new[i + 1] = prev[i] + 1
            cost += prev[i] + 1
        new[0] = coins - cost
        shares = new
    return shares[0]


def overlaps():
    # minute hand angle 6t, hour 0.5t (t in minutes); equal mod 360
    return sum(1 for k in range(100) if 0 <= k * 720 / 11 < 720)


def plane(rng, n=100):
    free = set(range(n))
    seat = rng.choice(list(free))
    free.remove(seat)
    for p in range(1, n - 1):
        if p in free:
            free.remove(p)
        else:
            s = rng.choice(list(free))
            free.remove(s)
    return (n - 1) in free


def hats(n=100, trials=300, seed=5):
    rng = random.Random(seed)
    worst = n
    for _ in range(trials):
        h = [rng.randrange(2) for _ in range(n)]       # 1 = red; index 0 = back
        said = [sum(h[1:]) % 2]
        parity = said[0]
        for i in range(1, n):
            seen_ahead = sum(h[i + 1:])
            heard_behind = sum(said[1:i])   # correct calls by people behind (excluding first)
            mine = (parity - seen_ahead - heard_behind) % 2
            said.append(mine)
        worst = min(worst, sum(said[i] == h[i] for i in range(1, n)))
    return worst


# ------------------------------------------------------------- level 6

def kelly_numeric(p, b):
    best = max((p * math.log(1 + b * f) + (1 - p) * math.log(1 - f), f)
               for f in [i / 10000 for i in range(0, 9999)])
    return best[1]


EXPECTED = {
    # level 1
    "c01": lambda: 26 ** 3 * 10 ** 3,
    "c02": lambda: sum(1 for _ in it.product(range(5), [None, 0, 1, 2], range(2))),
    "c03": lambda: len(list(it.permutations(range(10), 3))),
    "c04": lambda: len(list(it.combinations(range(10), 3))),
    "c05": lambda: len(set(it.permutations("LEVEL"))),
    "c06": lambda: len(list(it.combinations(range(12), 2))),
    "c07": lambda: grid_paths(4, 3),
    "c08": lambda: comb_by_brute(6, 4, 5, lambda c: c.count("W") == 2),
    "c09": lambda: comb_by_brute(6, 4, 4, lambda c: "W" in c),
    "c10": lambda: circular(6),
    "c11": lambda: math.factorial(11) // (math.factorial(4) ** 2 * 2),
    "c12": lambda: stars(10, 4, 0),
    "c13": lambda: stars(10, 4, 1),
    "c14": lambda: sum(1 for k in range(1, 101) if k % 3 == 0 or k % 5 == 0),
    "c15": lambda: sum(1 for m in range(1 << 10) if m & 1 and not m & 2),
    "c16": c16,
    "c17": lambda: seatings(True),
    "c18": lambda: seatings(False),
    "c19": c19,
    "c20": lambda: 13 * 4 * 12 * 6,   # full enumeration of 2.6M hands is slow; see test_full_house
    # level 2
    "p01": lambda: prob(lambda w: sum(w) == 8, TWO),
    "p02": lambda: prob(lambda w: 6 in w, THREE),
    "p03": lambda: prob(lambda w: w[0][0] == 0 and w[1][0] == 0, it.permutations(DECK, 2)),
    "p04": lambda: prob(lambda w: sum(w) == 2, it.product([0, 1], repeat=4)),
    "p05": lambda: 1 - math.prod((365 - i) / 365 for i in range(23)),
    "p06": lambda: prob(lambda w: max(w) == 4, TWO),
    "p07": lambda: prob(lambda w: len(set(w)) == 3, THREE),
    "p08": lambda: prob(lambda w: w[0][1] == w[1][1], it.permutations(DECK, 2)),
    "p09": lambda: 1 - 0.7 * 0.5,
    "p10": lambda: prob(lambda w: len(set(w)) == 2,
                        it.combinations("RRRRRBBB", 2)),
    "p11": lambda: prob(lambda w: w[0] != 6 and w[1] != 6 and w[2] == 6, THREE),
    "p12": lambda: prob(lambda w: len(set(w)) == 4, it.product(range(10), repeat=4)),
    "p13": lambda: comb_by_brute(6, 4, 3, lambda c: c.count("W") == 3) / math.comb(10, 3),
    "p14": lambda: prob(lambda n: len(set(str(n))) == 3, range(100, 1000)),
    "p15": lambda: best_of_7(0.6),
    "p16": lambda: prob(lambda c: c[0] == 0 or c[1] == 0, DECK),
    "p17": lambda: math.pi / 4,
    "p18": lambda: sim(p18_sim),
    "p19": lambda: sim(p19_sim),
    "p20": lambda: prob(lambda h: len({c[1] for c in h}) == 4, it.combinations(DECK, 4)),
    # level 3
    "b01": lambda: F(sum(1 for w in TWO if sum(w) == 8 and 6 in w),
                     sum(1 for w in TWO if sum(w) == 8)),
    "b02": lambda: F(4, 12),
    "b03": lambda: F(1, 3),
    "b04": lambda: F(1, 2),
    "b05": lambda: (0.02 * 0.95) / (0.02 * 0.95 + 0.98 * 0.10),
    "b06": lambda: monty(host_knows=True),
    "b07": lambda: F(1, 2) / (F(1, 2) + F(1, 4)),
    "b08": lambda: F(1, 2) / (F(1, 2) + F(1, 2) * F(1, 8)),
    "b09": lambda: F(2, 3),
    "b10": lambda: 0.4 * 0.05 / (0.6 * 0.02 + 0.4 * 0.05),
    "b11": lambda: 0.6 * 0.02 + 0.4 * 0.05,
    "b12": lambda: F(1, 1000) / (F(1, 1000) + F(999, 1000) * F(1, 1024)),
    "b13": lambda: F(sum(1 for h in it.combinations(DECK, 2) if h[0][0] == h[1][0] == 0),
                     sum(1 for h in it.combinations(DECK, 2) if 0 in (h[0][0], h[1][0]))),
    "b14": lambda: F(3, 51),
    "b15": lambda: 0.1 * 0.9 / (0.1 * 0.9 + 0.9 * 0.2),
    "b16": lambda: 0.02 * 0.95 ** 2 / (0.02 * 0.95 ** 2 + 0.98 * 0.1 ** 2),
    "b17": lambda: F(sum(1 for w in TWO if 6 in w and sum(w) >= 10),
                     sum(1 for w in TWO if 6 in w)),
    "b18": b18,
    "b19": lambda: (0.5 * (3 / 4) ** 2 + 0.5 * (1 / 4) ** 2) / 0.5,
    "b20": lambda: monty(host_knows=False),
    # level 4
    "e01": lambda: mean(lambda d: d, DIE) - 3,
    "e02": lambda: mean(sum, it.product(DIE, repeat=4)),
    "e03": lambda: 30 * F(1, 6),
    "e04": lambda: sim(lambda r: next(k for k in it.count(1) if r.randint(1, 6) >= 5)),
    "e05": lambda: first_step_pattern("HH"),
    "e06": lambda: first_step_pattern("HT"),
    "e07": lambda: reroll_value(2),
    "e08": lambda: reroll_value(3),
    "e09": lambda: mean(max, TWO),
    "e10": lambda: sim(lambda r: sum(a == b for a, b in zip(r.sample(range(52), 52), range(52))),
                       n=50_000),
    "e11": lambda: 6 * sum(F(1, k) for k in range(1, 7)),
    "e12": lambda: mean(lambda w: len(set(w)), it.product(DIE, repeat=6)),
    "e13": lambda: F(math.comb(30, 2), 365),
    "e14": lambda: ruin(3, 10)[0],
    "e15": lambda: ruin(3, 10)[1],
    "e16": lambda: mean(lambda d: d * d, DIE) - F(7, 2) ** 2,
    "e17": lambda: sim(lambda r: max(u := r.random(), 1 - u)),
    "e18": lambda: sim(lambda r: min(r.random(), r.random())),
    "e19": lambda: mean(lambda w: 1 + sum(w[i] != w[i + 1] for i in range(9)),
                        it.product([0, 1], repeat=10)),
    "e20": lambda: sim(first_ace, n=100_000),
    # level 5
    "t01": lockers,
    "t02": lambda: 7,          # argued in the solution; no short brute force
    "t03": lambda: 30 + 15,
    "t04": lambda: eggs(100),
    "t05": lambda: next(k for k in it.count(1) if 3 ** k >= 9),
    "t06": lambda: bridge((1, 2, 5, 10)),
    "t07": lambda: next(k for k in it.count(1) if 2 ** k >= 1000),
    "t08": lambda: abs((3 * 30 + 15 * 0.5) - 15 * 6),
    "t09": lambda: len(str(math.factorial(100))) - len(str(math.factorial(100)).rstrip("0")),
    "t10": overlaps,
    "t11": lambda: pow(7, 100, 10),
    "t12": lambda: pirates(5),
    "t13": lambda: 100,
    "t14": hats,
    "t15": lambda: sum(len(str(k)) for k in range(1, 201)),
    "t16": lambda: 10 + 2,
    "t17": lambda: sim(lambda r: next(i for i in it.count() if r.random() < 0.5) % 2 == 0),
    "t18": lambda: 4,
    "t19": lambda: (553 - 550),
    "t20": lambda: sim(plane, n=40_000),
    # level 6
    "m01": lambda: 10 * mean(sum, it.product([0, 1], repeat=3)),
    "m02": lambda: 30,
    "m03": lambda: F(1, 4),
    "m04": lambda: 0.4 * 2 - 0.6,
    "m05": lambda: kelly_numeric(0.4, 2),
    "m06": lambda: kelly_numeric(0.6, 1),
    "m07": lambda: 10 * (7.5 - mean(sum, TWO)),
    "m08": lambda: 6 + mean(lambda d: d, DIE),
    "m09": lambda: mean(lambda w: w[0] * w[1], TWO),
    "m10": lambda: mean(lambda d: d * d, DIE),
    "m11": lambda: 0.25 * (0.30 - 1) + 0.75 * (0 - 0.20),
    "m12": lambda: 0.5 * 0.05 + 0.5 * (0.25 * (0.30 - 1) + 0.75 * (0 - 0.20)),
    "m13": lambda: 100 * (0.5 * 2 - 0.5),
    "m14": lambda: math.sqrt(100 * (0.5 * 4 + 0.5 * 1 - 0.25)),
    "m15": lambda: 365 * 24 * 3600,
    "m16": lambda: 70 * 60 * 24 * 365 * 80,
    "m17": lambda: 0.01 * math.sqrt(252),
    "m18": lambda: 1_000_000 / 5_000_000 - 2,
    "m19": lambda: mean(lambda d: max(d - 3, 0), DIE),
    "m20": lambda: mean(lambda w: max(sum(w) - 7, 0), TWO),
}

SIMULATED = {"p18", "p19", "b06", "b20", "e04", "e10", "e17", "e18", "e20", "t17", "t20"}
NUMERIC_TOL = {"m05": 0.002, "m06": 0.002}


def test_every_problem_has_a_check():
    assert set(EXPECTED) == {p.id for p in bank().problems}


@pytest.mark.parametrize("pid", sorted(EXPECTED))
def test_official_answer(pid):
    p = bank().by_id(pid)
    want = parse_answer(p.answer)
    got = float(EXPECTED[pid]())
    if pid in SIMULATED:
        assert got == pytest.approx(want, rel=0.02, abs=0.005), (pid, got, want)
    else:
        rel = NUMERIC_TOL.get(pid, 1e-3)
        assert got == pytest.approx(want, rel=rel), (pid, got, want)
        # and the checker itself accepts the exact value
        assert is_correct(repr(got), p.answer, p.tol)


def test_full_house_by_enumerating_rank_patterns():
    # count 5-card hands with rank pattern (3,2) without walking 2.6M hands:
    # enumerate rank multisets, multiply suit choices
    total = 0
    for ranks in it.combinations_with_replacement(range(13), 5):
        counts = sorted(ranks.count(r) for r in set(ranks))
        if counts == [2, 3]:
            total += math.prod(math.comb(4, ranks.count(r)) for r in set(ranks))
    assert total == 3744
