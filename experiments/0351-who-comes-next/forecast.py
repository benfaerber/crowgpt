"""Previous dates supply the graph. A running prefix supplies current activity."""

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

from collections import Counter
from dataclasses import dataclass

import numpy as np
from rooks import SECOND, features, schedule
from scipy.optimize import minimize
from scipy.special import log_softmax

WINDOW = SECOND // 2
TAUS = np.array([1.0, 10.0, 60.0])
INPUT = ["recent_1", "recent_10", "recent_60", "since", "this_file", "earlier_days", "later", "close"]


def prefixes(group, events):
    """Emit the state at this call's end before looking up the next label."""
    idx = {name: i for i, name in enumerate(group.names)}
    active = np.zeros((group.size, len(TAUS)))
    counts = np.zeros(group.size)
    last = np.full(group.size, -np.inf)
    end_any, time, burst = 0, 0, 0
    for pos, m in enumerate(events):
        overlap = end_any > m.start
        if m.start - end_any >= 5 * SECOND:
            burst += 1
        end_any = max(end_any, m.end)
        if not m.call:
            continue
        i = idx[m.name]
        absence = np.minimum((m.end - last) / SECOND, 300)
        activity_at_end = active * np.exp(-(m.end - time) / SECOND / TAUS)
        info = np.column_stack([activity_at_end, absence, counts])
        yield pos, i, info, m.start - last, overlap, burst
        active *= np.exp(-(m.start - time) / SECOND / TAUS)
        active[i] += 1
        time = m.start
        counts[i] += 1
        last[i] = time


@dataclass
class Test:
    day: np.ndarray
    focal: np.ndarray
    target: np.ndarray
    candidates: np.ndarray
    inputs: np.ndarray
    flags: dict
    opportunities: int
    days: int
    graphs: dict

    @property
    def truth(self):
        return self.candidates == self.target[:, None]


def examples(g, files, slow=False):
    rows = []
    days = sorted({s[:8] for s in files})
    cum = np.zeros((3, g.size, g.size), dtype=np.int64)
    graphs = {}
    calls = 0
    for d, key in enumerate(days):
        short, long, _ = features(cum)
        graphs[key] = short
        historical = cum[0].diagonal().copy()
        todays = np.zeros_like(cum)
        for file, marks in sorted(files.items()):
            if file[:8] != key:
                continue
            if d:
                used = set()
                for p, i, prior, absent, overlap, burst in prefixes(g, marks):
                    calls += 1
                    if p + 1 >= len(marks):
                        continue
                    m, other = marks[p : p + 2]
                    gap = other.start - m.end
                    if not other.call or other.name == m.name:
                        continue
                    if not (WINDOW < gap <= 2 * SECOND if slow else 0 <= gap <= WINDOW):
                        continue
                    target = g.names.index(other.name)
                    rivals = np.delete(np.arange(g.size), i)
                    x = np.log1p(np.column_stack([prior, historical, 10 * long[i], 100 * short[i]]))[
                        rivals
                    ]
                    # These condition the evaluation only. None enter the model.
                    flags = {
                        "both_known": historical[i] > 0 and historical[target] > 0,
                        "first_half": d <= (len(days) - 1) // 2,
                        "last_half": d > (len(days) - 1) // 2,
                        "no_overlap": not overlap,
                        "first_in_burst": burst not in used,
                        "both_quiet": m.start >= 5 * SECOND
                        and min(absent[i], absent[target]) >= 5 * SECOND,
                        "partner": target in g.partners.get(i, ()),
                        "nonpartner": target not in g.partners.get(i, ()),
                    }
                    used.add(burst)
                    rows.append((key, i, target, rivals, x, flags))
            todays += schedule(g, marks)
        cum += todays
    day, focal, target, rivals, x, flags = zip(*rows)
    return Test(
        np.array(day),
        np.array(focal),
        np.array(target),
        np.stack(rivals),
        np.stack(x),
        {k: np.array([r[k] for r in flags]) for k in flags[0]},
        calls,
        len(days) - 1,
        graphs,
    )


def top(scores, truth):
    ties = scores == scores.max(1, keepdims=True)
    return (ties & truth).sum(1) / ties.sum(1)


def fit(source, target, include_close):
    x = source.inputs if include_close else source.inputs[:, :, :-1]
    mean, sd = x.mean((0, 1)), np.maximum(x.std((0, 1)), 1e-9)
    z = (x - mean) / sd
    totals = Counter(source.day)
    w = np.array([1 / totals[k] / len(totals) for k in source.day])
    y = source.truth

    def cost(theta):
        logp = log_softmax(z @ theta, axis=1)
        loss = -(w @ (logp * y).sum(1)) + 0.005 * (theta @ theta)
        grad = np.einsum("i,ij,ijk->k", w, np.exp(logp) - y, z) + 0.01 * theta
        return loss, grad

    fit = minimize(cost, np.zeros(z.shape[-1]), jac=True, method="L-BFGS-B")
    if not fit.success:
        raise RuntimeError(fit.message)
    logits = (target.inputs[:, :, : len(mean)] - mean) / sd @ fit.x
    logp = log_softmax(logits, axis=1)
    return top(logits, target.truth), -logp[target.truth] / np.log(2), fit.x


def evaluate(source, target):
    out = {INPUT[k]: top(target.inputs[:, :, k], target.truth) for k in (1, 4, 5, 6, 7)}
    params = {}
    for include in (False, True):
        key = "expanded" if include else "baseline"
        out[key], out[key + "_bits"], theta = fit(source, target, include)
        params[key] = dict(zip(INPUT, theta.tolist()))
    for k in ("recent_10", "this_file", "earlier_days", "later"):
        out["close_minus_" + k] = out["close"] - out[k]
    out["gain_bits"] = out["baseline_bits"] - out["expanded_bits"]
    out["gain_top"] = out["expanded"] - out["baseline"]
    out["expanded_minus_recent_10"] = out["expanded"] - out["recent_10"]
    return out, params


def daily(day, out, subset=None):
    if subset is None:
        subset = np.ones(len(day), bool)
    if not subset.any():
        return np.empty((0, len(out)))
    values = np.column_stack(list(out.values()))
    return np.vstack([values[subset & (day == k)].mean(0) for k in np.unique(day[subset])])


def shuffled(target, rng, draws):
    """Same permutation across all dates. Only the historical graph is relabeled."""
    n = target.inputs.shape[1] + 1
    perm = rng.random((draws, n)).argsort(1)
    sims = np.zeros(draws)
    for day in np.unique(target.day):
        graph = target.graphs[day].copy()
        np.fill_diagonal(graph, -np.inf)
        tied = graph == graph.max(1, keepdims=True)
        pred = tied / tied.sum(1, keepdims=True)
        codes = np.flatnonzero(target.day == day)
        cells = Counter(zip(target.focal[codes], target.target[codes]))
        for (a, b), freq in cells.items():
            sims += pred[perm[:, a], perm[:, b]] * (freq / len(codes))
    return sims / len(np.unique(target.day))
