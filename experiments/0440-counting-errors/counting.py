"""Stress the two rules without assuming coverage or precision is known."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / "0437-three-crows"
sys.path[:0] = [str(HERE), str(EARLIER)]
import absent_rank as ar  # isort: skip

import json
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from statistics import mean

import numpy as np
from scipy.stats import binom, poisson


@dataclass(frozen=True)
class Trial:
    key: tuple
    away: int
    target: tuple
    other: tuple
    callers: tuple

    @property
    def change(self):
        return self.target[1] - self.target[0]

    @property
    def fourth_change(self):
        return self.change + self.other[1] - self.other[0]


def trials():
    audit = json.loads((EARLIER / "audit.json").read_text())
    z = ar.read()[0]["calls"]
    ts = []
    for row, more in zip(audit["common"], audit["all_four"], strict=True):
        g, m, a = row["flock"], row["month"], row["away"]
        assert all(row[x] == more[x] for x in ("flock", "month", "away"))
        matrix = ar.timeline(z, (g, m), a)
        target = tuple(map(sum, matrix))
        assert list(target) == row["counts"]
        other = tuple(z[g, m, a, p, 4 - a, 0] for p in ar.PHASES)
        assert [v + w for v, w in zip(target, other, strict=True)] == more["counts"]
        t = Trial((g, m), a, target, other, tuple(zip(*matrix)))
        assert (t.change > 0) == (a == 1)
        ts.append(t)
    assert sum(sum(t.target) + sum(t.other) for t in ts) == 1213
    return ts


def pairs(ts):
    for x, y in product(ts, ts):
        if x.key == y.key and x.away == 1 and y.away == 3:
            yield x, y


def errors_to_flip(delta):
    """One count inserted or dropped affects the contrast by one."""
    return delta if delta > 0 else 1 - delta


def deterministic(ts):
    by_trial = []
    for t in ts:
        by_trial.append(
            {
                "key": list(t.key),
                "away": t.away,
                "delta": t.change,
                "to_flip": errors_to_flip(t.change),
                "four_listed_delta": t.fourth_change,
                "whole_flock": ("third" if t.fourth_change <= 0 else "unknown"),
            }
        )
    # A positive four-bird change can be reversed by the missing
    # individual's unreported pre-removal count. A nonpositive one cannot.
    fixed = [t for t in ts if t.fourth_change <= 0]
    margins = [x.change - y.change for x, y in pairs(ts)]
    raw = [x.target[1] + x.other[1] - y.target[1] - y.other[1] for x, y in pairs(ts)]
    return {
        "trials": by_trial,
        "paired": margins,
        "four_total_comparison": raw,
        "min_correct": sum(t.away == 3 for t in fixed),
        "max_correct": len(ts) - sum(t.away == 1 for t in fixed),
        "guaranteed": [
            {
                "errors": k,
                "first": sum(t.away == 1 and errors_to_flip(t.change) > k for t in ts),
                "third": sum(t.away == 3 and errors_to_flip(t.change) > k for t in ts),
                "paired": sum(x > 2 * k for x in margins),
            }
            for k in (0, 1, 2, 5, 10, 20)
        ],
    }


@lru_cache(maxsize=4096)
def distribution(n, keep, m, leak, extra):
    """Each recorded sequence gets one coin. Extras are independent per day."""
    p = binom.pmf(np.arange(n + 1), n, keep)
    q = binom.pmf(np.arange(m + 1), m, leak)
    z = np.convolve(p, q)
    if extra:
        hi = int(poisson.ppf(1.0 - 1e-14, extra))
        z = np.convolve(z, poisson.pmf(np.arange(hi + 1), extra))
    assert abs(z.sum() - 1) < 1e-11 and z.min() >= 0
    return z / z.sum()


def higher(a, b):
    """P(A > B) and P(A = B). Distributions start at zero."""
    n = min(len(a), len(b))
    tie = a[:n] @ b[:n]
    above = a[n:].sum() + a[1:n] @ np.cumsum(b[: n - 1])
    return float(np.clip(above, 0, 1)), float(tie)


def simulate(ts, before=1.0, during=1.0, leak=0.0, extra=0.0, missing=None):
    probs = {}
    correct = []
    class1 = []
    class3 = []
    for t in ts:
        p, q = [
            distribution(
                t.target[i] - (0 if missing is None else t.callers[missing][i]),
                s,
                t.other[i],
                leak,
                extra,
            )
            for i, s in enumerate((before, during))
        ]
        probs[t] = (p, q)
        rise, _ = higher(q, p)
        success = rise if t.away == 1 else 1 - rise
        correct.append(success)
        (class1 if t.away == 1 else class3).append(success)
    expected = []
    strict = []
    for x, y in pairs(ts):
        # X1-X0 > Y1-Y0, rearranged to keep non-negative integer support.
        big, tie = higher(np.convolve(probs[x][1], probs[y][0]), np.convolve(probs[y][1], probs[x][0]))
        strict.append(big)
        expected.append(big + 0.5 * tie)
    return {
        "per_trial": correct,
        "expected": mean(correct),
        "rank_1": mean(class1),
        "rank_3": mean(class3),
        "all_11": float(np.prod(correct)),
        "paired_credit": mean(expected),
        "all_5_strict": float(np.prod(strict)),
        "inputs": [before, during, leak, extra, missing],
    }


def main():
    ts = trials()
    scenarios = {"clean": simulate(ts)}
    for p in (0.05, 0.1, 0.25, 0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
        scenarios[f"retain_{p}"] = simulate(ts, p, p)
        scenarios[f"include_{p}"] = simulate(ts, leak=p)
    scenarios["include_1"] = simulate(ts, leak=1.0)
    for lam in (0.01, 0.1, 0.25, 0.5, 1, 2, 5):
        scenarios[f"extra_{lam}"] = simulate(ts, extra=lam)
    for i, v in enumerate(ar.RANKS):
        scenarios[f"omit_{v}"] = simulate(ts, missing=i)
    for args in [
        (1, 0.5),
        (1, 0.75),
        (0.75, 1),
        (0.5, 1),
        (0.8, 0.8, 0.05, 0.1),
        (0.9, 0.9, 0.01, 0.1),
        (0.5, 0.5, 0.1, 1),
    ]:
        scenarios["_".join(map(str, args))] = simulate(ts, *args)
    return {"bounds": deterministic(ts), "sensitivity": scenarios}
