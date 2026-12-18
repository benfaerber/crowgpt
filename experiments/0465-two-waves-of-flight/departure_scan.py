"""Thresholds anchored at playback onset. A missing flight is never a late flight."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0464-predicting-the-whole-alarm")]
import edited_alarms as ea  # isort: skip
from collections import Counter
from itertools import permutations, product

import numpy as np

CUT = 14
DRAWS = 99999


def design(x, axis):
    m = np.array([getattr(z, axis) or 0 for z in x]).reshape(-1, 4)
    assert [z.k for z in x] == list(ea.LENGTHS) * len(m)
    assert all(len({z.bird for z in x[i : i + 4]}) == 1 for i in range(0, len(x), 4))
    return m


def grid(m):
    t = np.arange(m.max() + 1)
    return np.repeat(np.arange(1, 4), len(t)), np.tile(t, 3)


def components(m):
    k, t = grid(m)
    later = m[:, :, None] > t
    bigger = np.arange(4)[:, None] >= k
    weights = np.where(bigger, k, k - 4)
    # weights are proportional to the difference in mean late indicators.
    return (later * weights).sum(1)


def stdscore(x, s):
    denom = np.sqrt((x * x).sum(0))
    return (s @ x) / np.where(denom > 0, denom, 1)


def detail(m, i):
    k, t = grid(m)
    return {
        "shortest_long": int(ea.LENGTHS[k[i]]),
        "cut_ms": int(20 * t[i]),
        "late_by_length": (m > t[i]).sum(0).tolist(),
    }


def scan(m, blocks):
    x = components(m)
    labels = np.unique(blocks)
    v = np.stack([x[blocks == g].sum(0) for g in labels])
    signs = np.array(list(product([1, -1], repeat=len(v))), float)
    score = stdscore(v, signs)
    a = abs(score)
    best = np.argmax(a[0])
    win = a.max(1)
    n = int((win >= win[0] - 1e-10).sum())
    return {
        "best": detail(m, best),
        "z": float(score[0, best]),
        "at_least": n,
        "orders": len(win),
        "tail": n / len(win),
    }


def predict(m, blocks):
    x = components(m)
    labels = np.unique(blocks)
    v = np.stack([x[blocks == g].sum(0) for g in labels])
    choices = []
    # Repeated grid entries encode the same selection. Only training scores break ties.
    for i in range(len(labels)):
        train = np.delete(v, i, axis=0)
        scores = stdscore(train, np.ones(len(train)))
        best = abs(scores).argmax()
        k, t = grid(m)
        value = (
            v[i, best] * np.sign(scores[best]) / ((4 - k[best]) * k[best] * (blocks == labels[i]).sum())
        )
        choices.append([int(ea.LENGTHS[k[best]]), int(t[best] * 20), float(value)])
    gains = np.array(choices)[:, 2]
    return {
        "choices": choices,
        "wins": int((gains > 0).sum()),
        "ties": int((gains == 0).sum()),
        "mean": float(gains.mean()),
    }


def conditional(m, seed, draws=DRAWS):
    """Randomly place times among a listener's actual flights, preserving the labels and ties.

    For every split there are a fixed number of late flights and long-call flight slots.
    The intersection follows a hypergeometric distribution within bird.
    Compare observed and shuffled assignments on the same standardized grid.
    """
    rng = np.random.default_rng(seed)
    k, t = grid(m)
    obs = np.zeros_like(k)
    sims = np.zeros((draws, len(k)), np.int16)
    expected = np.zeros(len(k))
    variance = np.zeros(len(k))
    included = []
    for row in m:
        slots = np.flatnonzero(row > 0)
        n = len(slots)
        if n < 2:
            continue
        included.append(len(slots))
        perm = np.array(list(permutations(slots)))
        long = slots[:, None] >= k
        late = row[perm][:, :, None] > t
        possible = (long & late).sum(1)
        obs += possible[0]
        sims += possible[rng.integers(len(perm), size=draws)]
        expectation = long.sum(0) * late[0].sum(0) / n
        var = expectation * (1 - long.mean(0)) * (n - late[0].sum(0)) / (n - 1)
        assert np.allclose(expectation, possible.mean(0)) and np.allclose(var, possible.var(0))
        expected += expectation
        variance += var
    scale = np.where(variance > 0, np.sqrt(variance), 1)
    z = (obs - expected) / scale
    vals = abs((sims - expected) / scale)
    ix = abs(z).argmax()
    fixed = int(np.flatnonzero((k == 2) & (t == CUT))[0]) if t.max() >= CUT else ix

    def record(i):
        a = abs(z[i])
        loc = int((vals[:, i] >= a - 1e-9).sum() + 1)
        adj = int((vals.max(1) >= a - 1e-9).sum() + 1)
        return {
            **detail(m, i),
            "late_long_informative": int(obs[i]),
            "expect": float(expected[i]),
            "z": float(z[i]),
            "local": loc,
            "adjusted": adj,
            "tail": adj / (draws + 1),
        }

    return {
        "birds": len(included),
        "n": sum(included),
        "orders": draws + 1,
        "best": record(ix),
        "fixed": record(fixed),
    }


def groups(x, key):
    return np.array([getattr(z, key) for z in x[::4]])


def delays(m):
    stay = m == 0
    early = (m > 0) & (m <= CUT)
    late = m > CUT
    table = Counter()
    by = []
    for i, row in enumerate(m):
        short = row[:2][row[:2] > 0]
        long = row[2:][row[2:] > 0]
        table["mix"] += int(early[i].any() and late[i].any())
        if len(long) and len(short):
            delta = long[:, None] - short[None, :]
            by.append(
                [
                    len(short),
                    len(long),
                    float((np.sign(delta) * 0.5 + 0.5).mean()),
                    float(20 * delta.mean()),
                ]
            )
    return {
        "miss": stay.sum(0).tolist(),
        "early": early.sum(0).tolist(),
        "late": late.sum(0).tolist(),
        "mix": table["mix"],
        "both": len(by),
        "comparisons": by,
        "later_given_both": float(np.mean([r[2] for r in by])) if by else None,
    }


def breakdown(x):
    out = {}
    for k, subset in [
        ("female", [z for z in x if z.sex == "F"]),
        ("male", [z for z in x if z.sex == "M"]),
        *[(str(o), [z for z in x if z.order == o]) for o in range(1, 6)],
        ("first_two", [z for z in x if z.order <= 2]),
        ("last_three", [z for z in x if z.order >= 3]),
    ]:
        out[k] = [
            [len(v), sum(0 < (z.leave or 0) <= CUT for z in v), sum((z.leave or 0) > CUT for z in v)]
            for v in ([z for z in subset if z.k == r] for r in ea.LENGTHS)
        ]
    return out


def run():
    x = [z for z in ea.load()[1] if z.k]
    assert len(x) == 96
    out = {"strata": breakdown(x)}
    for axis in ("leave", "reaction"):
        m = design(x, axis)
        q = out[axis] = {"table": delays(m)}
        for key in ("group", "actor"):
            b = groups(x, key)
            q[key] = scan(m, b)
            q[key]["held"] = predict(m, b)
        if axis == "leave":
            q["conditional"] = conditional(m, 46501)
        q["rank"] = [rank_test(m, k) for k in (1, 2, 3)]
        q["timing"] = [[*map(int, row)] for row in m]
        q["order"] = np.array([z.order for z in x]).reshape(-1, 4).tolist()
    return out


def rank_test(m, k=2):
    """Exact within-bird tail for the descriptive ordering of departure times."""
    total = 0
    means = []
    dist = Counter({0: 1})
    for row in m:
        s = int((row[:k] > 0).sum())
        h = int((row[k:] > 0).sum())
        if not s * h:
            continue
        times = row[row > 0]
        p = np.array(list(permutations(times)))
        margin = np.sign(p[:, s:, None] - p[:, None, :s]).sum((1, 2))
        # s*h lies in 1,2,3,4. Keep integer arithmetic for the reference.
        raw = margin * (12 // (s * h))
        means.append(float(0.5 + raw[0] / 24))
        total += int(raw[0])
        updated = Counter()
        for a, c in dist.items():
            for b, d in Counter(raw.tolist()).items():
                updated[a + b] += c * d
        dist = updated
    n = sum(dist.values())
    s = sum(v for k0, v in dist.items() if abs(k0) >= abs(total))
    return {
        "birds": len(means),
        "score": float(np.mean(means)) if means else None,
        "tail": s / n,
        "at_least": s,
        "orders": n,
    }
