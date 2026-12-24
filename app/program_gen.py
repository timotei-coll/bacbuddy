"""Big generated inputs for the subject III.3 problems ("design an efficient algorithm").

A slow algorithm (one that compares every value with every other) runs out of time on these, an
efficient one (one pass over the file) needs a few milliseconds. They are made again from a seed
when needed, so programs.json keeps only their expected outputs.
"""
import random
from functools import lru_cache

N = 100_000


def _chess_go(r):            # 2026 iunie: "position type" pairs (at most 10^4 numbers)
    return "\n".join(f"{r.randint(1, 300)} {r.randint(1, 2)}" for _ in range(5000)) + "\n"


def _bits(r):                # 2026 august: one 0 between two long runs of 1, the longest message is unique
    out = [0]
    while len(out) < N - 200:
        out += [1] * r.randint(0, 5) + [0]
    k = r.randint(1000, len(out) - 1000)
    while out[k] != 0:
        k += 1
    out[k:k + 1] = [0] + [1] * 40 + [0] + [1] * 40 + [0]
    return " ".join(map(str, out + [0])) + "\n"


def _museums(r):             # 2025 iunie: the free hours, then one interval per museum
    lines = ["14 19"]
    for _ in range(N - 1):
        a = r.randint(8, 21)
        lines.append(f"{a} {r.randint(a + 1, 22)}")
    return "\n".join(lines) + "\n"


def _lottery(r):             # 2025 iunie rezervă: 4-digit numbers, units digit not 0
    return " ".join(str(r.randint(100, 999) * 10 + r.randint(1, 9)) for _ in range(N)) + "\n"


def _solar(r):               # 2025 august: minZ minP, then the daily stocks
    days = [r.randint(1, 1000) if r.random() < 0.3 else r.randint(1, 600) for _ in range(N)]
    return "700 2000\n" + " ".join(map(str, days)) + "\n"


def _triangles(r):           # 2025 specială: triplets of sides, some right triangles in any order
    right = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17), (12, 16, 20), (15, 20, 25),
             (7, 24, 25), (20, 21, 29), (18, 24, 30), (16, 30, 34), (21, 28, 35), (12, 35, 37), (65, 72, 97)]
    lines = []
    for _ in range(N):
        t = list(r.choice(right)) if r.random() < 0.2 else [r.randint(1, 100) for _ in range(3)]
        r.shuffle(t)
        lines.append(" ".join(map(str, t)))
    return "\n".join(lines) + "\n"


def _ladder(r):              # 2024 iulie: one ladder of 30 marks, all the others shorter
    v = [r.randint(10, 10_000) for _ in range(N)]
    k = r.randint(1000, N - 1000)
    v[k:k + 30] = range(5000, 5030)
    v[k - 1], v[k + 30] = 4000, 7000
    return " ".join(map(str, v)) + "\n"


GENERATORS = {"chess_go": _chess_go, "bits": _bits, "museums": _museums, "lottery": _lottery,
              "solar": _solar, "triangles": _triangles, "ladder": _ladder}


@lru_cache(maxsize=16)
def generate(name: str, seed: int = 1) -> str:
    return GENERATORS[name](random.Random(seed))
