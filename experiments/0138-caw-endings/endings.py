"""Within-train and within-file tests. Use --test only after freezing the protocol."""

import argparse
import json
import pickle
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations, pairwise

import numpy as np
from scan import DATA, HERE, MAIN, NAMES, OUT
from sklearn.linear_model import LogisticRegression

FULL = [3] + list(range(5, len(NAMES)))
CORE = list(range(9, len(NAMES)))
SEED = 138


@dataclass
class Train:
    rid: int
    who: str
    x: np.ndarray
    quality: float
    flank: float
    regular: bool
    similar: bool
    single: bool = False


def trains(r, gap=85, flank=120, minimum=3):
    x = r["x"].astype(float)
    env = r["env"]
    if len(x) < minimum:
        return
    gaps = np.r_[x[0, 0], x[1:, 0] - x[:-1, 1], len(env) - x[-1, 1]]
    borders = np.r_[0, 1 + np.where(gaps[1:-1] >= gap)[0], len(x)]
    for a, b in pairwise(borders):
        if b - a < minimum or min(gaps[a], gaps[b]) < flank:
            continue
        z = x[a:b]
        if min(z[:, 4]) < 14 or max(z[:, 5]) > 80 or np.ptp(z[:, 3]) > 13:
            continue
        if min(np.diff(z[:, 0])) < 23 or min(z[:, 5]) < 14:
            continue
        confidence = min(
            max([p for t, u, p in r["det"] if t * 100 <= k < u * 100] or [0])
            for k in z[:, 2]
        )
        if confidence < 0.3:
            continue
        start, end = int(z[0, 0]), int(z[-1, 1])
        if any(
            np.mean(e < -100) > 0.05
            for e in [env[start - flank : start], env[end : end + flank]]
        ):
            continue
        interval = np.diff(z[:, 0])
        regular = max(interval) <= 1.45 * min(interval)
        # Bhattacharyya affinity of adjacent event spectra
        prob = 10 ** z[:, 18:]
        similar = np.sqrt(prob[1:] * prob[:-1]).sum(1).min() >= 0.82
        yield Train(
            r["id"], r["who"], z, confidence, min(gaps[a], gaps[b]), regular, similar
        )


def records(half, main_only=True):
    for f in sorted(OUT.glob("[0-9]*.pkl")):
        with f.open("rb") as stream:
            r = pickle.load(stream)
        if r["half"] == half and (not main_only or r["species"] == MAIN):
            yield r


def gather(half):
    groups = defaultdict(list)
    counts = Counter()
    for r in records(half, main_only=not half):
        counts[r["species"]] += 1
        groups[r["species"]].extend(trains(r))
    print("indexed", counts, flush=True)
    return groups


def differences(ts):
    return np.array([t.x[-1] - t.x[-2] for t in ts])


def fit(ts, cols):
    d = differences(ts)[:, cols]
    scale = np.maximum(d.std(axis=0), 1e-8)
    counts = Counter(t.who for t in ts)
    w = np.array([1 / counts[t.who] for t in ts])
    lr = LogisticRegression(C=0.1, fit_intercept=False, max_iter=500)
    lr.fit(
        np.vstack([d, -d]) / scale,
        np.repeat([1, 0], len(d)),
        sample_weight=np.tile(w, 2),
    )
    coef = np.zeros(len(NAMES))
    coef[cols] = lr.coef_[0] / scale
    return coef


def aggregate(keys, values):
    g = defaultdict(list)
    for k, v in zip(keys, values):
        g[k].append(v)
    return np.array([np.mean(values) for values in g.values()])


def summary(values, center=0):
    n = len(values)
    if not n:
        return None
    rng = np.random.default_rng(SEED)
    mean = values.mean()
    boot = np.concatenate(
        [rng.choice(values, size=(200, n)).mean(1) for _ in range(25)]
    )
    low, high = np.percentile(boot, [2.5, 97.5])
    p = None
    if n >= 5:
        count = 0
        for _ in range(50):
            signs = rng.integers(0, 2, size=(400, n), dtype=np.int8) * 2 - 1
            count += np.sum(
                np.abs(signs @ (values - center))
                >= abs((values - center).sum()) - 1e-10
            )
        p = (1 + int(count)) / 20001
    return {
        "n": n,
        "mean": round(float(mean), 5),
        "lo": round(float(low), 5),
        "hi": round(float(high), 5),
        "p": p,
    }


def compare(ts, delta):
    if not len(ts):
        return None
    a = aggregate([t.who for t in ts], 0.5 + 0.5 * np.sign(delta))
    return dict(pairs=len(ts), files=len({t.rid for t in ts}), **summary(a, 0.5))


def same_position(ts):
    g = defaultdict(list)
    for t in ts:
        g[t.rid].append(t)
    pairs = []
    for group in g.values():
        for a, b in combinations(group, 2):
            if len(a.x) == len(b.x):
                continue
            s, l = sorted([a, b], key=lambda t: len(t.x))
            pairs.append((s, l, len(s.x) - 1))
    return pairs


def repeat(ts):
    g = defaultdict(list)
    for t in ts:
        g[t.rid].append(t)
    obs, exp, who = [], [], []
    for group in g.values():
        if len(group) < 4:
            continue
        k = [len(t.x) for t in group]
        obs.append(np.mean(np.diff(k) == 0))
        exp.append(
            sum(v * (v - 1) for v in Counter(k).values()) / len(k) / (len(k) - 1)
        )
        who.append(group[0].who)
    if not who:
        return None
    a, b = aggregate(who, obs), aggregate(who, exp)
    return dict(files=len(who), actual=a.mean(), expected=b.mean(), **summary(a - b))


def score(ts, full, core):
    if not ts:
        return {}
    d = differences(ts)
    pairs = same_position(ts)
    out = {
        "full": compare(ts, d @ full),
        "core": compare(ts, d @ core),
        "repeats": repeat(ts),
    }
    if pairs:
        de = np.array([s.x[i] - l.x[i] for s, l, i in pairs])
        for name, coef in [("same", full), ("sameCore", core)]:
            out[name] = compare([s for s, l, i in pairs], de @ coef)
    return out


def checks(ts, full, core):
    d = differences(ts)
    out = {}
    for name, keep in [
        ("matchedLevel", lambda t: abs(t.x[-1, 3] - t.x[-2, 3]) < 1),
        ("similar", lambda t: t.similar),
        ("regular", lambda t: t.regular),
        (
            "strict",
            lambda t: t.quality >= 0.8 and t.similar and t.regular and t.flank >= 170,
        ),
        ("lowCrowd", lambda t: t.single),
        ("long", lambda t: len(t.x) >= 5),
    ]:
        sub = [t for t in ts if keep(t)]
        if sub:
            out[name] = score(sub, full, core)
    for name, delta in [
        ("first_to_second", np.array([t.x[1] - t.x[0] for t in ts])),
        ("prev_step", np.array([t.x[-2] - t.x[-3] for t in ts])),
        ("curvature", np.array([t.x[-1] - 2 * t.x[-2] + t.x[-3] for t in ts])),
    ]:
        out[name] = compare(ts, delta @ full)
    out["differences"] = {}
    for k in [3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]:
        out["differences"][NAMES[k]] = {
            "change": summary(aggregate([t.who for t in ts], d[:, k])),
            "fraction_increasing": compare(ts, d[:, k]),
        }
    return out


def low_crowd(ts):
    import joblib

    model = joblib.load(next((DATA / "experiments").glob("0109*/count_head.joblib")))
    root = next((DATA / "experiments").glob("0119*/windows"))
    scores = {}
    for t in ts:
        path = root / f"r{t.rid}.npz"
        if not path.exists():
            continue
        if t.rid not in scores:
            with np.load(path) as f:
                scores[t.rid] = (
                    f["start"],
                    model.predict_proba(f["embedding"])[:, 1],
                    f["american_crow"],
                    f["other"],
                )
        times, p, ac, other = scores[t.rid]
        idx = np.searchsorted(times, t.x[:, 2] / 100, side="right") - 1
        t.single = bool(
            np.all(
                (times[idx] + 3 > t.x[:, 2] / 100)
                & (p[idx] < 0.5826)
                & (ac[idx] >= 0.25)
                & (other[idx] < 0.05)
            )
        )


def holm(scores):
    tests = sorted(
        (scores[k]["p"] if scores.get(k) and scores[k]["p"] != None else 1, k)
        for k in ["full", "core", "same", "repeats"]
    )
    adjusted = {}
    value = 0.0
    for i, (p, k) in enumerate(tests):
        value = max(value, (4 - i) * p)
        adjusted[k] = min(1.0, value)
    return adjusted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    dev = gather(0)[MAIN]
    full, core = fit(dev, FULL), fit(dev, CORE)
    np.savez(OUT / "model.npz", full=full, core=core)
    print("train", score(dev, full, core), flush=True)
    groups = gather(1) if args.test else {MAIN: dev}
    results = {}
    for sp, ts in groups.items():
        s = score(ts, full, core)
        print(sp, s, flush=True)
        if sp == MAIN:
            s["holm"] = holm(s)
            if args.test:
                low_crowd(ts)
            s["checks"] = checks(ts, full, core)
        results[sp] = s
    target = HERE / "results.json" if args.test else OUT / "dev.json"
    target.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
