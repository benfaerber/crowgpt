"""Frozen variability features and recording-cluster contrasts."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / q)
    for q in ["0153-sound-before-silence", "0150-when-does-the-partner-enter"]
]
from measure import describe, scan

SCALE = np.array(
    json.loads((HERE.parent / "0154-hearing-a-pause/novelty.json").read_text())["scale"]
)
DATA = scan.DATA / "experiments"
METRICS = ["shape", "timing_ms", "peak_db"]


def variation(z):
    """One or many three-onset sequences. Only relative level shape."""
    q = z[..., 2:8].astype(float)
    return (abs(q - q.mean(-2, keepdims=True)) * 1.5 / SCALE).mean(axis=(-2, -1))


def metrics(z, t):
    u, v = np.diff(t)
    p = z[:, 1].astype(float)
    return [float(variation(z)), float(abs(u - v) * 10), float(np.ptp(p))]


def samples(y, t):
    return np.stack([describe(y[int(a) * 160 : (int(a) + 12) * 160]) for a in t])


def interval(values):
    v = np.asarray(values, dtype=float)
    if not len(v):
        return None
    rng = np.random.default_rng(156)
    s = np.concatenate([rng.choice(v, (250, len(v))).mean(1) for _ in range(20)])
    return [float(v.mean()), *np.quantile(s, [0.025, 0.975]).tolist()]


def paired(rows, group="who"):
    """One vote per cluster that supplies both conditions."""
    from collections import defaultdict

    cells = defaultdict(lambda: [[], []])
    for r in rows:
        cells[r[group]][int(r["condition"])].append(r["values"])
    both = [(np.mean(a, 0), np.mean(b, 0)) for a, b in cells.values() if a and b]
    if not both:
        return {"groups": 0}
    a, b = np.array(both).transpose(1, 0, 2)
    return {
        "groups": len(a),
        "lower": a.mean(0).tolist(),
        "higher": b.mean(0).tolist(),
        "delta": {name: interval(v) for name, v in zip(METRICS, (b - a).T)},
    }


def contrast(rows):
    """Average windows within clips, clips within contributor and condition.
    Resample contributors together for both conditions."""
    from collections import defaultdict

    cell = defaultdict(list)
    for r in rows:
        cell[r["who"], r["rid"], int(r["condition"])].append(r["values"])
    nested = defaultdict(list)
    for (w, clip, c), values in cell.items():
        nested[w, c].append(np.mean(values, 0))
    who = sorted({w for w, c in nested})
    out = {
        "rows": [int(sum(r["condition"] == q for r in rows)) for q in (0, 1)],
        "clips": [sum(c == q for w, k, c in cell) for q in (0, 1)],
        "contributors": [sum(c == q for w, c in nested) for q in (0, 1)],
    }
    if min(out["contributors"]) < 2:
        return out
    w = np.random.default_rng(157).exponential(size=(5000, len(who)))
    avg = []
    boot = []
    for q in (0, 1):
        idx = [i for i, k in enumerate(who) if (k, q) in nested]
        x = np.array([np.mean(nested[who[i], q], 0) for i in idx])
        avg.append(x.mean(0))
        boot.append(w[:, idx] @ x / w[:, idx].sum(1, keepdims=True))
    out.update(
        lower=avg[0].tolist(),
        higher=avg[1].tolist(),
        delta={
            m: [float(d), *np.quantile(v, [0.025, 0.975]).tolist()]
            for m, d, v in zip(METRICS, avg[1] - avg[0], (boot[1] - boot[0]).T)
        },
    )
    return out
