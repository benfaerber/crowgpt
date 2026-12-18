"""Which of two listener starts followed an occupied, rather than empty, slot?"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0418-shared-grid")]
import same_slot as grid  # isort: skip

import json

import numpy as np

pm, ta = grid.pm, grid.ta
S = grid.S


def delays(t, s, g, day, x, step, rng):
    i, confirmed = grid.eligible(x, step)
    v = {
        "when": x["time"][i],
        "sound": x["pred"][i],
        "local": confirmed,
        "coin": rng.integers(0, 2, len(i)).astype(bool),
    }
    seg = x["segment"][i]
    for label in ("age", "delay", "prior_age", "prior_delay", "day"):
        v[label] = np.full(len(i), -1, np.int64)
    for k in np.unique(seg):
        m = g == k
        y = t[m & s]
        assert np.unique(day[m]).size == 1 and np.all(np.diff(y) >= 0)
        r = seg == k
        v["day"][r] = day[m][0]
        for label, off in (("", 0), ("prior_", -3 * S)):
            q = v["when"][r] + off
            good = (q >= t[m].min() + 2 * S) & (q + 800000 <= t[m].max())
            d = np.r_[y, 10**15][np.searchsorted(y, q)] - q
            v[label + "age"][r] = grid.pr.age(y, q)
            v[label + "delay"][r] = np.where(good & (d >= 100000) & (d <= 800000), d, -1)
    ix = np.lexsort((v["when"], v["day"]))
    assert np.all(np.diff(v["when"][ix])[np.diff(v["day"][ix]) == 0] > 350000)
    return {k: z[ix] for k, z in v.items()}


def read(stage):
    rng = np.random.default_rng(419)
    design, ids, paths, _ = pm.sd.load()
    names = sorted({b for _, p in design.values() for b in p})
    quality = json.loads((pm.HERE / "results.json").read_text())["sessions"]
    keys = [k for k, v in design.items() if v[0] == "random" and quality[str(k)]["pass"]]
    result = {}
    for n, k in enumerate(keys):
        with np.load(paths[k], allow_pickle=False) as f:
            v = delays(
                f["t"], f["side"] == ids[k], f["segment"], f["day"], pm.load(k), pm.period(k), rng
            )
        result[k] = names.index(design[k][1][0]), v
        stage.update(n + 1, len(keys))
    return result


def faster(x, y):
    """Fraction of pairs where the delay in x is shorter than the one in y."""
    x = np.sort(x)
    l, r = np.searchsorted(x, y), np.searchsorted(x, y, side="right")
    return float((l + r).mean() / (2 * len(x)))


def scoring(ref, width=50):
    probs = ta.response_table(ref, width)
    mean = (probs.sum(0) - probs) / (len(probs) - 1)
    rule = np.stack([probs, mean])
    return ta.credit(rule[:, :, :, None] - rule[:, :, None, :])


def trials(v, seconds=1800, low=100, local=False, half=None, coin=False, prior=False, quiet=True):
    slot = v["sound"].copy()
    ix = "prior_" if prior else ""
    delay = v[ix + "delay"]
    ok = (delay >= low * 1000) & (delay <= 800_000)
    if quiet:
        ok &= v[ix + "age"] >= 2 * S
    if local:
        ok &= v["local"]
    if coin:
        ok &= ~slot
        slot = v["coin"]
    if half is not None:
        ok &= (np.arange(len(ok)) >= len(ok) // 2) == half
    blocks = np.unique(
        np.column_stack([v["day"][ok], v["when"][ok] // (seconds * S)]), axis=0, return_inverse=True
    )[1]
    delays, slots = delay[ok], slot[ok]
    for start, end in zip(*ta.m.l.et.split(blocks)):
        x = delays[start:end]
        use = slots[start:end]
        if use.any() and not use.all():
            yield x[use], x[~use]


def compare(v, rule, **settings):
    bins = rule.shape[-1]
    sums = np.zeros((bins, bins))
    n = np.zeros(2, np.int64)
    blocks = 0
    counts = 0
    base = 0
    for x, y in trials(v, **settings):
        ix, iy = ta.codes(x, bins), ta.codes(y, bins)
        a, b = np.bincount(ix, minlength=bins), np.bincount(iy, minlength=bins)
        mass = np.outer(a, b)
        pairs = len(x) * len(y)
        weight = pairs / (len(x) + len(y))
        sums += mass / (len(x) + len(y))
        n += [len(x), len(y)]
        counts += pairs
        base += weight * faster(x, y)
        blocks += 1
    if not blocks:
        return None
    scores = np.einsum("abkl,kl->ab", rule, sums / sums.sum())
    return {"n": n.tolist(), "blocks": blocks, "comparisons": counts}, scores, base / sums.sum()


def signed(x):
    return grid.pr.d.ps.signs(x)


def gain_test(matrix, people):
    # Each hypothetical assignment uses its own 20-rival mean.
    value = matrix[np.arange(len(people)), people].mean()
    rng = np.random.default_rng(4190)
    orders = people[rng.random((99999, len(people))).argsort(1)]
    distribution = matrix[np.arange(len(people)), orders].mean(1)
    return {
        "observed": float(value),
        "mean": float(distribution.mean()),
        "p": float((1 + np.sum(distribution >= value - 1e-12)) / 100000),
    }


def evaluate(data, ref, width=50, period=None, details=False, **settings):
    rule = scoring(ref, width)
    rows = []
    for k, (bird, v) in data.items():
        if period is not None and pm.period(k) != period:
            continue
        result = compare(v, rule, **settings)
        if result is None:
            continue
        summary, score, base = result
        rows.append((bird, k, summary, score, base))
    if not rows:
        return {"birds": 0}
    people = np.unique([z[0] for z in rows])
    by = np.stack([np.mean([s for b, _, _, s, _ in rows if b == k], axis=0) for k in people])
    fast = np.array([np.mean([f for b, _, _, _, f in rows if b == k]) for k in people])
    ix = np.arange(len(by))
    a, b = by[ix, 0, people], by[ix, 1, people]
    v = {
        "birds": len(people),
        "sessions": len(rows),
        "n": np.sum([r["n"] for _, _, r, _, _ in rows], 0).tolist(),
        "blocks": sum(r["blocks"] for _, _, r, _, _ in rows),
        "comparisons": sum(r["comparisons"] for _, _, r, _, _ in rows),
        "own": float(a.mean()),
        "pooled": float(b.mean()),
        "faster": float(fast.mean()),
        "gain": signed(a - b),
        "over_shorter": signed(a - fast),
    }
    if details:
        v["shuffle"] = gain_test(by[:, 0] - by[:, 1], people)
        v["listeners"] = [
            {"listener": int(k), "own": u, "pooled": g, "faster": e}
            for k, u, g, e in zip(people, a, b, fast)
        ]
        v["reports"] = {
            k: {**r, "own": float(s[0, b]), "pooled": float(s[1, b]), "faster": float(f)}
            for b, k, r, s, f in rows
        }
    return v


CONFIG = {
    "main": {"details": True},
    "five": {"seconds": 300},
    "brief": {"seconds": 90},
    "local": {"local": True},
    "fine": {"width": 25},
    "coarse": {"width": 100},
    "over200": {"low": 200},
    "over250": {"low": 250},
    "fast": {"period": 0.5},
    "slow": {"period": 1.0},
    "first": {"half": False},
    "second": {"half": True},
    "coin": {"coin": True},
    "prior": {"prior": True},
    "all": {"quiet": False},
}
