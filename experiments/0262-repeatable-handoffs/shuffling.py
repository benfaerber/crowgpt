"""Conditional gap randomization and hand-enumerated controls."""

import itertools

import numpy as np
from replay import by, daily, score

# isort: split
from direction import test


def layout(g):
    # Grouped by pair and day in the same order as our aggregation.
    ordered = []
    weights = []
    sections = []
    targets = []
    dyads = []
    d = 0
    for h in by(g, "pair").values():
        start = d
        for v in by(h, "date").values():
            files = by(v, "file")
            for rows in files.values():
                a = np.array([r["sign"] for r in rows])
                assert set(a) == {-1, 1}
                sections.append(slice(len(ordered), len(ordered) + len(a)))
                ordered.extend(rows)
                weights.extend(
                    np.where(a == 1, 1 / sum(a == 1), -1 / sum(a == -1)) / len(files)
                )
                targets.extend([d] * len(a))
            d += 1
        dyads.append(slice(start, d))
    w = np.zeros((len(ordered), d))
    w[np.arange(len(w)), targets] = weights
    return ordered, w, sections, dyads


def statistic(values, w, dyads):
    a = values @ w
    total = 0
    for part in dyads:
        d = a[:, part]
        n = d.shape[1]
        total += (d.sum(1) ** 2 - np.sum(d * d, axis=1)) / (n * (n - 1))
    return total / len(dyads)


def null(g, reps=100000):
    rows, w, sections, dyads = layout(g)
    speeds = np.array([r["speed"] for r in rows])
    obs = statistic(speeds[None, :], w, dyads)[0]
    assert abs(obs - score(g)["statistic"]) < 1e-10
    r = np.random.default_rng(262)
    vals = []
    for j in range(0, reps, 2048):
        n = min(2048, reps - j)
        a = np.empty((n, len(rows)))
        for part in sections:
            s = speeds[part]
            a[:, part] = r.permuted(np.broadcast_to(s, (n, len(s))), axis=1)
        vals.append(statistic(a, w, dyads))
    sample = np.concatenate(vals)
    hits = sum(sample >= obs - 1e-12)
    return {
        "observed": obs,
        "mean": sample.mean(),
        "interval": np.percentile(sample, [2.5, 97.5]),
        "draws": reps,
        "hits": hits,
        "p": (1 + hits) / (reps + 1),
    }


def verify():
    # One pair, three days, A then B faster on the first two, slower on the last.
    g = [
        {
            "pair": (0, 1),
            "file": k,
            "date": k,
            "sign": s,
            "speed": v,
            "short": int(v >= 0.7),
        }
        for k, vals in enumerate(((0.9, 0.1), (0.8, 0.2), (0.3, 0.5)))
        for s, v in zip((1, -1), vals, strict=True)
    ]
    d = np.array([0.8, 0.6, -0.2])
    assert np.allclose([r["diff"] for r in daily(g)], d)
    a, w, _, dyads = layout(g)
    z = score(g, primary=True)
    mat = np.triu(np.outer(d, d), 1) / 3
    obs = (0.8 * 0.6 - 0.8 * 0.2 - 0.6 * 0.2) / 3
    assert np.isclose(z["statistic"], obs)
    # Swapping the two assignments in each recording is exactly a day flip here.
    values = np.array([r["speed"] for r in a]).reshape(3, 2)
    draws = []
    for bits in itertools.product((0, 1), repeat=3):
        draws.append(
            np.concatenate(
                [v[::-1] if b else v for b, v in zip(bits, values, strict=True)]
            )
        )
    q = statistic(np.stack(draws), w, dyads)
    exact = sum(q >= obs - 1e-12) / 8
    # Both the observed contrast (up to global reversal) and the all-agree one qualify.
    assert exact == 0.5 and z["p"] == test(mat)["p"] == exact
    # Multiple recordings on one day: averaging recordings must ignore unequal counts.
    plus = g + [r | {"file": 7, "sign": -r["sign"]} for r in g[:2]] * 3
    assert np.allclose([r["diff"] for r in daily(plus)], [0, 0.6, -0.2])
    t, w, _, dyads = layout(plus)
    assert np.isclose(
        statistic(np.array([[r["speed"] for r in t]]), w, dyads)[0],
        score(plus)["statistic"],
    )
    return {"enumerated": len(q), "p": exact, "average_files": True}
