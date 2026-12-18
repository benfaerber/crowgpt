"""Transplant the four-period score to independent bird onset logs."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0390-phase-errors")]
import joint as j  # isort: skip

import importlib.util
from collections import defaultdict
from itertools import combinations, permutations

import numpy as np

DRAWS = 9999
S = j.S


def finch():
    path = HERE.parent / "0342-other-flocks" / "run.py"
    spec = importlib.util.spec_from_file_location("finch_session", path)
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    groups, _, files = lib.read()
    return groups["II"], files


def trains(group, marks, lo, hi, scale):
    seq = defaultdict(list)
    for m in marks:
        if m.call and m.name in group.names:
            seq[group.names.index(m.name)].append(m.start)
    out = []
    for who, x in sorted(seq.items()):
        d = np.diff(x)
        indices = 1 + np.flatnonzero((d < lo) | (d > hi))
        for v in np.split(np.asarray(x, np.int64), indices):
            if len(v) >= 3:
                out.append(j.Train(who, int(v[0]) * scale, np.diff(v) * scale))
    return sorted(out, key=lambda t: t.first)


def candidates(series):
    for i, t in enumerate(series):
        for k in range(i + 1, len(series)):
            other = series[k]
            if other.first >= t.last + S:
                break
            if j.eligible(t, other, S):
                yield i, k, tuple(sorted((t.who, other.who)))


def selected(a, b):
    i, h = np.where(np.abs(a[:, None, 0] - b[None, :, 0]) <= S)
    return j.score(a[i], b[h])


def real(g, files, lo=200000, hi=4000000, scale=2):
    outcome = {}
    for stem, marks in files.items():
        by = defaultdict(list)
        seq = trains(g, marks, lo, hi, scale)
        states = [j.choices(t)[0] for t in seq]
        for i, k, key in candidates(seq):
            x = selected(states[i], states[k])
            if len(x):
                x[:, :3] /= scale
                by[key].append(x[:, :4])
        for key, rows in by.items():
            outcome[(stem, *key)] = np.vstack(rows)
    return outcome


def compact(rows):
    if not rows:
        return {"n": 0}
    x = np.vstack(rows)
    return {
        "n": len(x),
        "gain": float(x[:, 0].mean()),
        "paired": float(x[:, 1].mean()),
        "crossed": float(x[:, 2].mean()),
        "together": float(x[:, 3].mean()),
    }


def overview(g, outcome):
    rows = list(outcome.values())
    partner = [x for (stem, i, k), x in outcome.items() if k in g.partners.get(i, ())]
    else_rows = [x for (stem, i, k), x in outcome.items() if k not in g.partners.get(i, ())]
    return {"all": compact(rows), "partner": compact(partner), "nonmate": compact(else_rows)}


def shuffle(g, marks, rng, n=DRAWS):
    seq = trains(g, marks, 200000, 4000000, 2)
    versions = [j.choices(t)[:-1] for t in seq]
    # Keep one random orientation per run across every dyad to which it contributes.
    # Sample lazily to avoid retaining arrays for inactive runs.
    select = {}
    edges = list(combinations(range(g.size), 2))
    w = np.zeros((len(edges), n + 1))
    m = np.zeros((len(edges), n + 1), int)
    for i, k, key in candidates(seq):
        for idx in (i, k):
            if idx not in select:
                select[idx] = np.r_[0, rng.integers(len(versions[idx]), size=n, dtype=np.int32)]
        a, b = j.pairs(versions[i], versions[k])
        row = edges.index(key)
        ix = select[i], select[k]
        w[row] += a[ix] / 2
        m[row] += b[ix]
    return edges, w, m


def averages(w, m):
    return np.divide(w, m, where=m > 0, out=np.zeros_like(w))


def exact(g, edges, w, m):
    """Equal dyads with zero on missing links. Use a common null per dyad."""
    male = [i for i, s in enumerate(g.sex) if s == "M"]
    female = [i for i, s in enumerate(g.sex) if s == "F"]
    truth = [g.partners[i][0] for i in male]
    possible = [truth] + [list(order) for order in permutations(female) if list(order) != truth]
    assert len(possible) == 24 and len(male) == 4
    z = averages(w, m)
    gain = z[:, 0]
    adj = gain - z[:, 1:].mean(1)
    idx = np.array(
        [
            [edges.index(tuple(sorted((i, k)))) for i, k in zip(male, order, strict=True)]
            for order in possible
        ]
    )
    out = {"links": int((m[np.unique(idx), 0] > 0).sum()), "actual_counts": m[idx[0], 0].tolist()}
    for label, x in (("gain", gain), ("vs_rotation", adj)):
        score = x[idx].mean(1)
        out[label] = {
            "value": float(score[0]),
            "mean": float(score.mean()),
            "at_least": int((score >= score[0] - 1e-12).sum()),
            "assignments": len(score),
        }
    return out


def null(z):
    assert np.isfinite(z).all()
    return {
        "actual": float(z[0]),
        "draws": len(z) - 1,
        "expected": float(z[1:].mean()),
        "range": np.quantile(z[1:], [0.025, 0.975]).tolist(),
        "p": float((z >= z[0] - 1e-12).mean()),
    }


def transfer(g, files, rng, update):
    result = {}
    original = real(g, files)
    check = real(g, files, 2 * S, 8 * S, 1)
    all_w = []
    all_m = []
    for i, (d, marks) in enumerate(sorted(files.items(), key=lambda x: int(x[0]))):
        edges, w, m = shuffle(g, marks, rng)
        description = overview(g, {k: v for k, v in original.items() if k[0] == d})
        verify = description["all"]
        assert m[:, 0].sum() == verify["n"] and np.all(m.sum(0))
        z = averages(w.sum(0), m.sum(0))
        np.testing.assert_allclose(verify["gain"], z[0])
        description["randomized"] = null(z)
        result[d] = description
        all_w.append(w)
        all_m.append(m)
        update(i + 1, len(files))
    w = np.stack(all_w)
    m = np.stack(all_m)
    daily = averages(w.sum(1), m.sum(1))
    outcome = null(daily.mean(0))
    outcome["positive_dates"] = int((daily[:, 0] > 0).sum())
    outcome["omit_one"] = ((daily[:, 0].sum() - daily[:, 0]) / 3).tolist()
    outcome["passes"] = (
        outcome["actual"] >= 0.01 and outcome["p"] <= 0.05 and outcome["positive_dates"] >= 3
    )
    return {
        "days": result,
        "balanced": outcome,
        "pooled": overview(g, original),
        "original_scale": overview(g, check),
        "later_links": exact(g, edges, w[1:].sum(0), m[1:].sum(0)),
        "first_day_links": exact(g, edges, w[0], m[0]),
    }
