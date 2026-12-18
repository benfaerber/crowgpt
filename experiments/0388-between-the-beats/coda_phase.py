"""Within-interval phase and sensitivity to who enters the sample."""

import itertools
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass

import codas as c
import numpy as np


@dataclass(frozen=True)
class Pulse:
    day: int
    bout: int
    direction: int
    period: float
    delay: float

    @property
    def u(self):
        return self.delay / self.period


def sequences(bout, lo=2, hi=8, edge=False):
    """Return sustained intervals and sustained individual onsets, indexed by voice."""
    windows, points = {}, {}
    for i, row in bout.voices.items():
        keep = [False] + [c.valid(a, b, lo, hi) for a, b in itertools.pairwise(row)] + [False]
        windows[i] = [
            (a.t, b.t)
            for k, (a, b) in enumerate(itertools.pairwise(row))
            if keep[k + 1] and (edge or keep[k] and keep[k + 2])
        ]
        points[i] = [a.t for k, a in enumerate(row) if a.ok and (edge or keep[k] and keep[k + 1])]
    return windows, points


def sample(bout, **kwargs):
    windows, points = sequences(bout, **kwargs)
    for i, x in windows.items():
        for j, t in points.items():
            if i == j:
                continue
            for a, b in x:
                k = bisect_right(t, a)
                while k < len(t) and t[k] < b:
                    yield Pulse(bout.day, bout.idx, 1 if j > i else -1, b - a, t[k] - a)
                    k += 1


def vector(p):
    """Reciprocal observations get opposite rotations within a bout."""
    return np.exp(2j * np.pi * p.u * p.direction)


def vectors(rows):
    bybout = defaultdict(list)
    for p in rows:
        bybout[p.day, p.bout].append(vector(p))
    return {k: np.mean(x) for k, x in sorted(bybout.items())}


def rotations(rows, seed, n=99999):
    rng = np.random.default_rng(seed)
    b = vectors(rows)
    num = Counter(d for d, j in b)
    phases = np.array([z / (len(num) * num[d]) for (d, j), z in b.items()])
    y = float(phases.sum().real)
    higher = 0
    for i in range(0, n, 1000):
        shift = np.exp(2j * np.pi * rng.random((min(1000, n - i), len(phases))))
        higher += int(np.count_nonzero((shift @ phases).real >= y - 1e-12))
    return (higher + 1) / (n + 1)


def summary(rows, seed):
    if not rows:
        return {"rows": 0}
    b = vectors(rows)
    d = defaultdict(list)
    for (day, j), z in b.items():
        d[day].append(z.real)
    period = np.array([v.period for v in rows])
    phase = np.array([v.u for v in rows])
    edge = np.abs(phase - 0.5) > 0.25
    return {
        "rows": len(rows),
        "bouts": len(b),
        "day_ids": list(d),
        "day_counts": [len(v) for v in d.values()],
        "cosine": c.evidence([np.mean(v) for v in d.values()], seed),
        "pooled": float(np.cos(2 * np.pi * phase).mean()),
        "fraction_edge": float(edge.mean()),
        "phase_histogram": np.histogram(phase, np.linspace(0, 1, 21))[0].tolist(),
        "period_edge": float(period[edge].mean()) if edge.any() else None,
        "period_middle": float(period[~edge].mean()) if (~edge).any() else None,
    }


def configurations(bouts, largest, seed):
    all_rows = [p for b in bouts for p in sample(b)]
    by_id = {b.idx: b for b in bouts}
    result = {"main": summary(all_rows, seed)}
    if not all_rows:
        return result
    result["main"]["rotation_p"] = rotations(all_rows, seed)
    result["duets"] = summary([p for p in all_rows if len(by_id[p.bout].voices) == 2], seed)
    result["drop_largest"] = summary([p for p in all_rows if by_id[p.bout].unit != largest], seed)
    result["strict"] = summary([p for b in bouts for p in sample(b, lo=3, hi=5)], seed)
    result["all_starts"] = summary([p for b in bouts for p in sample(b, edge=True)], seed)
    result["guard"] = summary([p for p in all_rows if min(p.delay, p.period - p.delay) > 0.05], seed)
    m = result["main"]["cosine"]
    result["passes"] = (
        m["n"] >= 6
        and m["mean"] >= 0.15
        and m["p"] <= 0.05
        and m["ci"][0] > 0
        and min(m["delete_one"]) > 0
        and result["drop_largest"].get("cosine", {}).get("mean", 0) > 0
    )
    return result
