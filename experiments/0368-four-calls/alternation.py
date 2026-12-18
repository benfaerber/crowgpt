import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]


import itertools
import math
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from rooks import SECOND


def triangle(t):
    return (t + 2) * (t + 1) // 2 if t >= 0 else 0


def cumulative(x, y, d):
    """How many placements 0≤i≤x, 0≤j≤y have j−i ≤ d?"""
    # Reflect the first coordinate and count (x−i)+j ≤ d+x in a rectangle.
    t = d + x
    return triangle(t) - triangle(t - x - 1) - triangle(t - y - 1) + triangle(t - x - y - 2)


def has_four(word):
    return "ABAB" in word or "BABA" in word


@lru_cache(None)
def avoid(a, b, last=""):
    """Count binary strings with these remaining counts avoiding alternation."""
    if a == b == 0:
        return 1
    return sum(
        avoid(a - (c == "A"), b - (c == "B"), (last + c)[-3:])
        for c, n in (("A", a), ("B", b))
        if n > 0 and not has_four(last + c)
    )


def shuffle(a, b):
    n = math.comb(a + b, a)
    return (n - avoid(a, b)) / n


def order(a, b, d, gap):
    """The earlier letter wins a start tie, used only in the unfiltered control."""
    merged = sorted([(i, "A", j) for i, j in a] + [(i + d, "B", j + d) for i, j in b])
    clear = all(v[2] + gap <= w[0] for v, w in itertools.pairwise(merged))
    return has_four("".join(c for _, c, _ in merged)), clear


@dataclass(frozen=True)
class Weights:
    possible: int
    valid: int
    any_order: int
    alternating: int

    @property
    def p(self):
        return self.alternating / self.valid


def placements(a, b, width, gap=0):
    """Exact support. Both sets start at 0 and must fit the span individually."""
    for t in (a, b):
        assert t[0][0] == 0 and all(i < j for i, j in t)
        assert all(q[1] + gap <= r[0] for q, r in itertools.pairwise(t))
    x, y = width - a[-1][1], width - b[-1][1]
    assert x >= 0 and y >= 0 and gap >= 0
    cuts = {-x, y + 1}
    for start, end in a:
        for u, v in b:
            # At these integers the ordering changes, a gap becomes too short,
            # or it becomes just long enough. A tie at an endpoint is allowed.
            for pos in (start - u, start - v - gap + 1, end + gap - u):
                if -x < pos <= y:
                    cuts.add(pos)
    cuts = sorted(cuts)
    all_mass = legal = unfiltered = alternating = 0
    for lo, hi in itertools.pairwise(cuts):
        count = cumulative(x, y, hi - 1) - cumulative(x, y, lo - 1)
        assert count > 0
        four, clear = order(a, b, lo, gap)
        all_mass += count
        unfiltered += count * four
        legal += count * clear
        alternating += count * (clear and four)
    assert all_mass == (x + 1) * (y + 1)
    return Weights(all_mass, legal, unfiltered, alternating)


@dataclass(frozen=True)
class Block:
    colony: str
    file: str
    pair: tuple
    start: int
    mate: bool | None
    word: str
    mass: Weights
    random_order: float

    @property
    def date(self):
        return self.file[:8]

    @property
    def hit(self):
        return int(has_four(self.word))


def measure(marks, start, width, gap, group=None, colony="A", stem=""):
    stop = start + width
    if len(marks) < 4 or not all(m.call and start <= m.start < m.end <= stop for m in marks):
        return None
    if any(v.end + gap > w.start for v, w in itertools.pairwise(marks)):
        return None
    pair = tuple(sorted({m.name for m in marks}))
    if len(pair) != 2:
        return None
    train = [[m for m in marks if m.name == bird] for bird in pair]
    if min(map(len, train)) < 2:
        return None
    mate = None
    if group is not None:
        i, j = (group.names.index(x) for x in pair)
        mate = j in group.partners.get(i, ())
    a, b = [[(m.start - q[0].start, m.end - q[0].start) for m in q] for q in train]
    word = "".join("AB"[pair.index(m.name)] for m in marks)
    w = placements(a, b, width, gap)
    assert w.valid > 0 and (w.alternating > 0 if has_four(word) else w.valid > w.alternating)
    assert order(a, b, train[1][0].start - train[0][0].start, gap) == (has_four(word), True)
    return Block(colony, stem, pair, start, mate, word, w, shuffle(len(a), len(b)))


def blocks(files, group=None, colony="A", width=5 * SECOND, phase=0, gap=0):
    out = []
    for stem, marks in sorted(files.items()):
        stop = max((m.end for m in marks), default=0)
        usable = (stop - phase) // width
        table = defaultdict(list)
        for m in marks:
            i = max(0, (m.start - phase) // width)
            j = min(usable - 1, (max(m.start, m.end - 1) - phase) // width)
            for k in range(i, j + 1):
                table[k].append(m)
        for k, part in table.items():
            event = measure(part, phase + k * width, width, gap, group, colony, stem)
            if event:
                out.append(event)
    return out


def tails(prob, observed):
    """Exact Poisson binomial null for the number of blocks with an alternation."""
    pmf = np.array([1.0])
    for p in prob:
        pmf = np.convolve(pmf, [1 - p, p])
    assert np.isclose(pmf.sum(), 1)
    return {
        "expected": math.fsum(prob),
        "p_high": min(1.0, float(pmf[observed:].sum())),
        "p_low": min(1.0, float(pmf[: observed + 1].sum())),
    }


def describe(rows, dates, seed=368):
    if not rows:
        return {"blocks": 0}
    observed = sum(r.hit for r in rows)
    rates = {}
    for key, p in [
        ("rhythms", [r.mass.p for r in rows]),
        ("order_only", [r.random_order for r in rows]),
        ("allow_overlap", [r.mass.any_order / r.mass.possible for r in rows]),
    ]:
        rates[key] = tails(p, observed)
    diff = np.zeros((20000, 2))
    rng = np.random.default_rng(seed)
    for colony, days in sorted(dates.items()):
        table = np.zeros((len(days), 2))
        for r in rows:
            if r.colony == colony:
                table[days.index(r.date)] += [r.hit - r.mass.p, 1]
        assert int(table[:, 1].sum()) == sum(r.colony == colony for r in rows)
        diff += rng.multinomial(len(days), np.full(len(days), 1 / len(days)), size=len(diff)) @ table
    ok = diff[:, 1] > 0
    assert ok.any()
    interval = np.quantile(diff[ok, 0] / diff[ok, 1], [0.025, 0.975])
    variable = [r for r in rows if 0 < r.mass.alternating < r.mass.valid]
    strata = defaultdict(list)
    for r in rows:
        strata[r.colony, r.date].append(r.hit - r.mass.p)
    assert set(dates) >= {r.colony for r in rows}
    day_diffs = [sum(s) for _, s in sorted(strata.items())]
    return {
        "blocks": len(rows),
        "calls": sum(len(r.word) for r in rows),
        "pairs": len({(r.colony, r.pair) for r in rows}),
        "files": len({r.file for r in rows}),
        "dates": len(strata),
        "informative": len(variable),
        "informative_dates": len({(r.colony, r.date) for r in variable}),
        "informative_pairs": len({(r.colony, r.pair) for r in variable}),
        "forced_yes": sum(r.mass.alternating == r.mass.valid for r in rows),
        "forced_no": sum(r.mass.alternating == 0 for r in rows),
        "observed": observed,
        "excess": (observed - rates["rhythms"]["expected"]) / len(rows),
        "date_interval": interval.tolist(),
        "draws_nonempty": int(ok.sum()),
        "dates_positive": sum(s > 0 for s in day_diffs),
        "dates_negative": sum(s < 0 for s in day_diffs),
        **rates,
    }
