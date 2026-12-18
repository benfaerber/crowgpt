"""The difference of the two reply windows has a zero expected value under steady calling."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0407-the-second-call"),
    str(HERE.parent / "0408-pairs-on-replay"),
]
import doublet as dt  # isort: skip
import replay_pairs as rp  # isort: skip

import json
from functools import lru_cache

import numpy as np

PRIMARY = 100_000
STEP = 200_000
PRE = -600_000
HEIGHT = 50_000


@lru_cache(maxsize=1)
def design():
    measures = json.loads((dt.pm.HERE / "results.json").read_text())["sessions"]
    birds, sides, paths, _ = dt.pm.sd.load()
    return {
        int(k): (birds[int(k)][1][0], sides[int(k)], paths[int(k)])
        for k, z in measures.items()
        if z["pass"]
    }


def two(t, origin, lo=PRIMARY):
    """Last dimension is early and late starts, not an indicator."""
    k = origin + lo
    a = np.searchsorted(t, k)
    b = np.searchsorted(t, k + STEP)
    c = np.searchsorted(t, k + 2 * STEP)
    return np.stack([b - a, c - b], axis=-1)


def augment(d, t):
    a, b = d["a"], d["b"]
    d["between"] = np.searchsorted(t, a) == np.searchsorted(t, b)
    d["silent"] = d["between"] & d["quiet"]
    for name, lo in [
        ("main", PRIMARY),
        ("preshift", PRIMARY + HEIGHT),
        ("later", PRIMARY + 2 * HEIGHT),
        ("before_b", -2 * STEP),
    ]:
        d[name] = two(t, b, lo)
    d["before_a"] = two(t, a, PRE)


def random_session(k, distance):
    subject, side, path = design()[k]
    slots = dt.exposure(dt.pm.load(k), dt.pm.period(k), distance)
    with np.load(path, allow_pickle=False) as f:
        d = dt.responses(slots, f["t"], f["segment"], f["side"] == side, f["day"], augment)
    day = d["day"]
    blocks = np.unique(np.stack([day, d["b"] // 1_800_000_000], axis=1), axis=0, return_inverse=True)[1]
    d["code"] = blocks * 4 + d["group"]
    return subject, d


def random_contrast(d, kind="main"):
    a = d[kind] if kind in ("main", "preshift", "later", "before_a", "before_b") else d["main"]
    if kind in ("silent", "between", "confirmed"):
        keep = d[kind]
    elif kind in ("first", "last"):
        keep = (np.arange(len(a)) < len(a) // 2) == (kind == "first")
    else:
        keep = np.ones(len(a), bool)
    code = d["code"][keep]
    if not len(code):
        return None
    n = (int(code.max()) // 4 + 1) * 4
    counts = np.bincount(code, minlength=n).reshape(-1, 4)
    sums = np.stack([np.bincount(code, weights=y, minlength=n) for y in a[keep].T], axis=-1).reshape(
        -1, 4, 2
    )
    ok = counts.min(axis=1) > 0
    if not ok.any():
        return None
    w = 1 / (1 / counts[ok]).sum(axis=1)
    means = np.average(sums[ok] / counts[ok, :, None], axis=0, weights=w)
    return point(means, int(counts[ok, 3].sum()))


def point(means, n):
    early, late = dt.COEFFICIENT @ means
    return {
        "n": n,
        "rates": means.tolist(),
        "early": float(early),
        "late": float(late),
        "gain": float(late - early),
    }


def packed(table, labels=None):
    if labels:
        n = {}
        for k, z in table.items():
            s = labels[k][0]
            n[s] = n.get(s, 0) + z["n"]
        table = {k: v for k, v in table.items() if n[labels[k][0]] >= 10}
        summary = rp.rep.together(table, labels)
        groups = {k: labels[k][0] for k in table}
    else:
        summary = {"recipient": dt.ps.signs([z["gain"] for z in table.values()])}
        groups = {k: k for k in table}
    if not table:
        return summary
    rates = np.mean(
        [
            np.mean([v["rates"] for k, v in table.items() if groups[k] == s], axis=0)
            for s in sorted(set(groups.values()))
        ],
        axis=0,
    )
    summary["components"] = point(rates, sum(z["n"] for z in table.values()))
    summary["counts"] = [v["n"] for v in table.values()]
    return summary


def test_random(step, target):
    subjects = {}
    tables = {}
    kinds = [
        "main",
        "between",
        "silent",
        "before_a",
        "before_b",
        "preshift",
        "later",
        "confirmed",
        "first",
        "last",
    ]
    for k in design():
        if dt.pm.period(k) != step:
            continue
        s, d = random_session(k, round(target / step))
        assert s not in subjects
        subjects[s] = k
        for kind in kinds:
            v = random_contrast(d, kind)
            if v is not None:
                tables.setdefault(kind, {})[k] = v
    return {k: packed(t) for k, t in tables.items()}


def silence(t, a, b):
    return np.searchsorted(t, a) == np.searchsorted(t, b)


def natural_day(d, kind):
    """Compare all isolated controls to a particular pair's timing."""
    t = d.clean if kind == "clean" else d.replies
    pairs = d.pair.copy()
    singles = d.single.copy()
    if kind == "confirmed":
        pairs &= d.confirmed
        singles &= d.confirmed
    lo = {
        "main": PRIMARY,
        "preshift": PRIMARY + HEIGHT,
        "later": PRIMARY + 2 * HEIGHT,
        "before_b": -2 * STEP,
    }.get(kind, PRIMARY)
    pre = two(t, d.t, PRE)
    solo = two(t, d.t, lo)
    pair = two(t, d.t + d.delay, lo)
    bins = d.time // 1_800_000_000
    out = []
    for label in np.unique(bins[pairs]):
        controls = np.flatnonzero(singles & (bins == label))
        if len(controls) < 5:
            continue
        for i in np.flatnonzero(pairs & (bins == label)):
            a = b = controls
            gap = d.delay[i]
            if kind in ("between", "silent"):
                extra = 2_000_000 if kind == "silent" else 0
                if not silence(t, d.t[i] - extra, d.t[i] + gap):
                    continue
                a = controls[silence(t, d.t[controls] - extra, d.t[controls] + gap)]
                ok = silence(t, d.t[controls] - gap - extra, d.t[controls])
                b = controls[ok & (d.observed_before[controls] >= gap + extra)]
                if min(len(a), len(b)) < 5:
                    continue
            base_a = pre[a].mean(0)
            base_b = pre[b].mean(0)
            base_all = (base_a + base_b + pre[i]) / 3
            first = two(t, d.t[a] + gap, lo).mean(0)
            second = solo[b].mean(0)
            both = pair[i]
            if kind == "subtract":
                first = first - base_a
                second = second - base_b
                both = both - pre[i]
                base_all = np.zeros(2)
            if kind == "silent":
                base_all = np.zeros(2)
            if kind == "before_a":
                first = base_a
                second = base_b
                base_all = (first + second) / 2
                both = pre[i]
            out.append(np.stack([base_all, second, first, both]))
    return out


def test_natural(data, labels):
    result = {}
    for kind in (
        "main",
        "between",
        "silent",
        "before_a",
        "before_b",
        "preshift",
        "later",
        "confirmed",
        "clean",
        "subtract",
    ):
        table = {}
        halves = [{}, {}]
        for k, days in data.items():
            rows = np.asarray([r for d in days for r in natural_day(d, kind)])
            if len(rows):
                table[k] = point(rows.mean(0), len(rows))
            if kind == "main":
                j = len(rows) // 2
                for h, chunk in zip(halves, (rows[:j], rows[j:]), strict=True):
                    if len(chunk):
                        h[k] = point(chunk.mean(0), len(chunk))
        result[kind] = packed(table, labels)
        if kind == "main":
            result["first"], result["last"] = [packed(v, labels) for v in halves]
    return result


def overlap(labels):
    x = {v[0] for k, v in design().items() if dt.pm.period(k) == 0.5}
    y = {v[0] for k, v in design().items() if dt.pm.period(k) == 1.0}
    z = {v[1] for v in labels.values()}
    return {
        "fast_slow": len(x & y),
        "fast_replays": len(x & z),
        "slow_replays": len(y & z),
        "all": len(x & y & z),
        "any": len(x | y | z),
    }


def passes(d):
    return all(
        v["mean"] >= 0.02 and v["positive"] * 2 > v["n"] and v["p"] <= 0.05
        for v in (d["random_0.5"]["main"]["recipient"], d["replay_0.5"]["main"]["source"])
    )
