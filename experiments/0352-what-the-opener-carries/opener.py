"""Matched comparison of sounds from the same caller in one file."""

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
sys.path.insert(0, str(HERE.parent / "0343-voice-check"))

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from rooks import SECOND
from scipy.optimize import minimize
from scipy.special import expit

BASE = ("history", "mic_level", "floor", "duration")
SOUND = ("ear", "spectrum")
QUIET = ("background_ear", "background_spectrum")
RULES = {
    "base": BASE,
    "with_voice": BASE + SOUND,
    "with_quiet": BASE + QUIET,
    "voice": ("duration", *SOUND),
    "quiet": QUIET,
}


def history(row, events, group, bird, past):
    """Small activity summary before onset, with a separate clock for the mate."""
    now = events[row].start
    partners = [group.names[i] for i in group.partners[bird]]
    self_name = group.names[bird]
    bins = [[], [], []]
    for k in past:
        m = events[k]
        if m.call:
            which = 0 if m.name == self_name else 1 if m.name in partners else 2
            bins[which].append((now - m.start) / SECOND)
    return np.log1p(
        [
            value
            for v in bins
            for value in [min([300.0, *v]), *(sum(gap <= w for gap in v) for w in (1, 5, 30, 120))]
        ]
    )


@dataclass
class Matches:
    pos: np.ndarray
    neg: np.ndarray
    bird: np.ndarray
    unit: np.ndarray
    date: np.ndarray
    file: np.ndarray

    @property
    def used(self):
        return np.unique(np.concatenate([self.pos, self.neg]))

    def weight(self, use):
        """All comparisons in a file and bird share one unit of weight."""
        birds, bi = np.unique(self.bird[use], return_inverse=True)
        _, ri = np.unique(
            np.stack([self.bird[use], self.file[use]], axis=1), axis=0, return_inverse=True
        )
        files = np.bincount(bi, weights=1 / np.bincount(ri)[ri])
        return 1 / np.bincount(ri)[ri] / files[bi] / len(birds)


def match(part, y, group, files, low=0, high=0.5, reverse=False, accept=None, mate_quiet=False):
    pools = defaultdict(lambda: [[], []])
    recent = np.zeros((len(y), 15))
    for k, (stem, row, bird) in enumerate(zip(part["stem"], part["row"], y)):
        events = files[stem]
        j = row + (-1 if reverse else 1)
        if bird not in group.partners or not 0 <= j < len(events):
            continue
        a, b = events[row], events[j]
        gap = a.start - b.end if reverse else b.start - a.end
        if not b.call or a.name == b.name or not low * SECOND <= gap <= high * SECOND:
            continue
        if accept is not None and not accept(a):
            continue
        assert a.name == group.names[bird] and a.start == part["start"][k]
        recent[k] = history(row, events, group, bird, range(row - int(reverse)))
        if mate_quiet and (a.start < 5 * SECOND or recent[k, 7] > 0):
            continue
        outcome = int(group.names.index(b.name) in group.partners[bird])
        pools[stem, int(bird)][outcome].append(k)
    part["history"] = recent
    part["duration"] = np.log((part["end"] - part["start"]) / SECOND)[:, None]
    rows = []
    for (stem, i), (nonmate, mate) in pools.items():
        unit = next(j for j, u in enumerate(group.units) if i in u)
        for a in mate:
            for b in nonmate:
                rows.append((a, b, i, unit, int(stem[:8]), stem))
    if not rows:
        raise ValueError("No matched comparisons")
    return Matches(*(np.asarray(c) for c in zip(*rows)))


def pair_fit(x, weight):
    def loss(w):
        margin = x @ w
        return (
            weight @ np.logaddexp(0, -margin) + 0.005 * (w @ w),
            -x.T @ (weight * expit(-margin)) + 0.01 * w,
        )

    fit = minimize(
        loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B", options={"gtol": 1e-7, "maxiter": 300}
    )
    if not fit.success:
        raise RuntimeError(fit.message)
    return fit.x


def delta(part, m, train, keys):
    ix = np.unique(np.r_[m.pos[train], m.neg[train]])
    blocks = {}
    for key in keys:
        x = part[key].astype(float)
        z = (x - x[ix].mean(0)) / np.maximum(x[ix].std(0), 1e-6)
        blocks[key] = (np.clip(z[m.pos], -5, 5) - np.clip(z[m.neg], -5, 5)) / np.sqrt(x.shape[1])
    return blocks


def predict(part, m, hold="date", rules=RULES):
    folds = getattr(m, hold)
    estimates = {k: np.zeros(len(folds)) for k in rules}
    for d in np.unique(folds):
        test, train = folds == d, folds != d
        if not np.any(train):
            raise ValueError("Fewer than two eligible folds")
        assert (
            len(np.intersect1d(np.r_[m.pos[test], m.neg[test]], np.r_[m.pos[train], m.neg[train]])) == 0
        )
        blocks = delta(part, m, train, dict.fromkeys(k for v in rules.values() for k in v))
        w = m.weight(train)
        for key, names in rules.items():
            x = np.column_stack([blocks[k] for k in names])
            estimates[key][test] = x[test] @ pair_fit(x[train], w)
    return estimates


def totals(m):
    return {
        "birds": len(set(m.bird)),
        "units": len(set(m.unit)),
        "dates": len(set(m.date)),
        "caller_files": len(set(zip(m.bird, m.file))),
        "within": len(set(m.pos)),
        "outside": len(set(m.neg)),
        "comparisons": len(m.pos),
    }


def bootstrap(m, arr, rng, draws=10000):
    """Resample entire test dates or birds with predictions held fixed."""
    days, di = np.unique(m.date, return_inverse=True)
    birds, bi = np.unique(m.bird, return_inverse=True)
    _, fi = np.unique(np.stack([m.file, m.bird], axis=1), axis=0, return_inverse=True)
    cell = bi * len(days) + di
    count = np.bincount(fi)[fi]
    size = len(birds) * len(days)
    sums = np.stack(
        [
            np.bincount(cell, weights=col / count, minlength=size)
            for col in np.column_stack([arr, np.ones(len(arr))]).T
        ]
    )
    sums = sums.reshape(-1, len(birds), len(days))
    sampled_days = rng.multinomial(len(days), np.ones(len(days)) / len(days), size=draws)
    totals = sums @ sampled_days.T
    valid = totals[-1] > 0
    means = totals[:-1] / np.maximum(totals[-1:], 1e-12)
    by_day = means.sum(1) / valid.sum(0)
    by_bird = sums[:-1].sum(2) / sums[-1].sum(1)
    sampled_birds = rng.multinomial(len(birds), np.ones(len(birds)) / len(birds), size=draws)
    by_bird = by_bird @ sampled_birds.T / len(birds)
    return np.quantile(by_day, [0.025, 0.975], axis=1).T, np.quantile(by_bird, [0.025, 0.975], axis=1).T


def report(m, margins, seed=352):
    w = m.weight(np.ones(len(m.pos), bool))
    results = {"support": totals(m)}
    values = {}
    for k, z in margins.items():
        values[k + "_rank"] = 0.5 + 0.5 * np.sign(z)
        values[k + "_bits"] = np.logaddexp(0, -z) / np.log(2)
    for name in ("base", "with_quiet"):
        values["gain_over_" + name + "_rank"] = values["with_voice_rank"] - values[name + "_rank"]
        values["gain_over_" + name + "_bits"] = values[name + "_bits"] - values["with_voice_bits"]
    array = np.column_stack(list(values.values()))
    day, bird = bootstrap(m, array, np.random.default_rng(seed))
    for k, v, di, bi in zip(values, w @ array, day, bird):
        results[k] = {"mean": float(v), "day": di.tolist(), "bird": bi.tolist()}
    results["passed"] = all(
        min(r["bird"][0], r["day"][0]) > 0 for k, r in results.items() if k.startswith("gain_")
    )
    return results
