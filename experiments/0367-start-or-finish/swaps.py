"""Rank tests with uniform permutations respecting the observable timing window."""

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

from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from rooks import SECOND

HORIZON = 2 * SECOND
MIN_DIFF = 50000
DRAWS = 9999


@dataclass(frozen=True)
class Pair:
    stem: str
    first: str
    next: str
    d: int
    gap: int
    second: int
    mate: bool

    @property
    def date(self):
        return self.stem[:8]


def exchanges(files, groups, years=(2020, 2022), guard=50000, repeats=False, reverse=False):
    observations = []
    for year in years:
        g = groups[year]
        mates = {(g.names[a], g.names[b]) for a, bs in g.partners.items() for b in bs}
        for stem, marks in sorted(files[year].items()):
            prior = 0
            for k, (m, n) in enumerate(pairwise(marks)):
                left = prior
                prior = max(prior, m.end)
                if not m.call or not n.call or left > m.start:
                    continue
                if k + 2 < len(marks) and marks[k + 2].start < n.end:
                    continue
                if (m.name == n.name) != repeats:
                    continue
                d, e = m.end - m.start, n.end - n.start
                if not (80000 <= d <= 1250000 and 80000 <= e <= 1250000):
                    continue
                gap = n.start - m.end
                a, b = m.name, n.name
                if reverse:
                    d, e, a, b = e, d, b, a
                if gap < guard or d + gap > HORIZON:
                    continue
                observations.append(Pair(stem, a, b, d, gap, e, (a, b) in mates))
    return observations


def assign(duration, limit, draws, rng):
    """For nested feasible sets, draw uniformly among remaining candidates."""
    pool = np.sort(np.asarray(duration))
    count = np.searchsorted(pool, limit, side="right")
    n = len(limit)
    if len(pool) != n or np.any(np.diff(limit) < 0) or np.any(count <= np.arange(n)):
        raise ValueError("Impossible or unsorted constraints")
    rows = np.tile(pool, (draws, 1))
    ix = np.arange(draws)
    for i, stop in enumerate(count):
        if stop > i + 1:
            k = rng.integers(i, stop, size=draws)
            rows[:, i], rows[ix, k] = rows[ix, k], rows[:, i].copy()
    return rows


def ordered(rows, finish, guard):
    d = np.array([r.d for r in rows])
    gap = np.array([r.gap for r in rows])
    t = gap if finish else d + gap
    limit = HORIZON - t if finish else t - guard
    rank = np.argsort(limit, kind="stable")
    assert (d <= limit).all()
    return d[rank], t[rank], limit[rank]


def contrast(d, t, limit, constrain=True):
    """The earlier index always has the tighter limit."""
    i, j = np.triu_indices(len(t), 1)
    sign = np.sign(t[j] - t[i])
    diff = d[..., j] - d[..., i]
    ok = np.abs(diff) >= MIN_DIFF
    if constrain:
        ok &= d[..., j] <= limit[i]
    eligible = ok.sum(-1)
    direction = (np.sign(diff) * sign * ok).sum(-1)
    return np.stack([direction, eligible], axis=-1)


def rank_score(values):
    return 0.5 + 0.5 * values[..., 0] / np.where(values[..., 1] > 0, values[..., 1], 1)


def weights(dates, rng, size=20000):
    out = np.zeros((size, len(dates)))
    for year in sorted({d[:4] for d in dates}):
        which = np.array([d.startswith(year) for d in dates])
        n = int(which.sum())
        out[:, which] = rng.multinomial(n, np.ones(n) / n, size=size)
    return out


def rank_tests(cases, finish, guard, rng, draws=DRAWS):
    groups = defaultdict(list)
    for r in cases:
        groups[r.first, r.next, r.stem].append(r)
    dates = sorted({r.date for r in cases})
    by_date = np.zeros((len(dates), 2))
    all_counts = np.zeros(2)
    sim = np.zeros((draws, 2))
    birds, links, seen = set(), set(), set()
    used = 0
    comparisons = 0
    for (a, b, stem), rows in groups.items():
        if len(rows) < 2:
            continue
        d, t, limit = ordered(rows, finish, guard)
        if np.ptp(d) < MIN_DIFF:
            continue
        w = 1 / (len(rows) - 1)
        observed = contrast(d, t, limit)
        all_counts += w * contrast(d, t, limit, False)
        by_date[dates.index(stem[:8])] += w * observed
        comparisons += int(observed[1])
        if observed[1] > 0:
            i, j = np.triu_indices(len(rows), 1)
            ok = (np.abs(d[i] - d[j]) >= MIN_DIFF) & (d[j] <= limit[i])
            used += len(np.unique(np.r_[i[ok], j[ok]]))
            birds.update((a, b))
            links.add((a, b))
            seen.add(stem[:8])
        for k in range(0, draws, 256):
            vals = assign(d, limit, min(draws - k, 256), rng)
            sim[k : k + len(vals)] += w * contrast(vals, t, limit)
    actual = by_date.sum(0)
    value = float(rank_score(actual))
    total = weights(dates, rng) @ by_date
    interval = np.quantile(rank_score(total), [0.025, 0.975]).tolist()
    result = {
        "events": len(cases),
        "eligible_events": used,
        "birds": len(birds),
        "directed_pairs": len(links),
        "dates": len(seen),
        "comparisons": comparisons,
        "rank": value,
        "naive": float(rank_score(all_counts)),
        "interval": interval,
        "empty_resamples": int((total[:, 1] == 0).sum()),
    }
    if draws:
        null = rank_score(sim)
        result.update(
            p=(1 + int((np.abs(null - 0.5) >= abs(value - 0.5) - 1e-12).sum())) / (draws + 1),
            null_mean=float(null.mean()),
            null_interval=np.quantile(null, [0.025, 0.975]).tolist(),
        )
    return result


def tests(cases, guard, rng, draws=DRAWS):
    result = {k: rank_tests(cases, k == "finish", guard, rng, draws) for k in ("start", "finish")}
    if draws:
        low, high = sorted(result, key=lambda k: result[k]["p"])
        result[low]["adjusted"] = min(1, 2 * result[low]["p"])
        result[high]["adjusted"] = max(result[low]["adjusted"], result[high]["p"])
    return result
