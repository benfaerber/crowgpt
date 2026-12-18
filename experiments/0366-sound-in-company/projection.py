"""Learn cross-bird A/C contrasts while leaving the focal and recording date out."""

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

sys.path[:0] = [
    str(HERE.parent / k) for k in ("0365-context-marks", "0364-across-the-array", "0343-voice-check")
]

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from location import quality
from marks import average, read, strata, summary
from voice import read as audio

MODEL = {
    "call": ("spectrum", "ear"),
    "background": ("background_spectrum", "background_ear"),
    "level": ("mic_level",),
    "duration": ("duration",),
}
DRAWS = 19999


def sources():
    data, _, codes = read()
    measured = audio()
    for k in ("start", "end", "stem", "name", "row", "margin"):
        np.testing.assert_array_equal(data[k], measured[k])
    return annotate({**data, **measured}), codes


def annotate(data):
    data["duration"] = np.log((data["end"] - data["start"]) / 1e6)[:, None]
    data["loudness"] = data["db"][np.arange(len(data["db"])), data["mic"]]
    return data


def scales(train, test, index, test_ids, keys):
    x, y = [], []
    for k in keys:
        sample = np.asarray(train[k][index], float)
        mean = sample.mean(0)
        sd = np.maximum(sample.std(0), 1e-7)

        def block(v, mean=mean, sd=sd):
            return np.clip((v - mean) / sd, -5, 5) / np.sqrt(v.shape[1])

        x.append(block(sample))
        y.append(block(np.asarray(test[k][test_ids], float)))
    return np.column_stack(x), np.column_stack(y)


def project(train, test, examples, focus, keys, roster, other=False):
    """Keep one projection per training bird. Swapping A/C reverses that column."""
    base = focus[0]
    enroll = [
        r
        for r in examples
        if r.name != base.name and r.day != base.day and (not other or r.day[:4] != base.day[:4])
    ]
    assert all(s.name == base.name and s.day == base.day for s in focus)
    idx = np.unique(np.concatenate([np.r_[r.a, r.c] for r in enroll]))
    take = np.unique(np.concatenate([np.r_[r.a, r.c] for r in focus]))
    assert not np.intersect1d(train["date"][idx], test["date"][take]).size
    assert not np.intersect1d(train["name"][idx], test["name"][take]).size
    x, t = scales(train, test, idx, take, keys)
    delta = np.array(
        [x[np.searchsorted(idx, r.c)].mean(0) - x[np.searchsorted(idx, r.a)].mean(0) for r in enroll]
    )
    labels = [r.name for r in enroll]
    diff = average(delta, labels, [r.weight for r in enroll])
    diff /= np.maximum(1e-10, np.linalg.norm(diff, axis=1, keepdims=True))
    out = np.zeros((len(take), len(roster)))
    out[:, np.searchsorted(roster, np.unique(labels))] = t @ diff.T
    return take, out


def scores(train, test, rows, cases, keys, roster, other=False):
    out = np.zeros((len(test["start"]), len(roster)))
    holdout = defaultdict(list)
    for r in cases:
        holdout[r.name, r.day].append(r)
    for focus in holdout.values():
        take, projection = project(train, test, rows, focus, keys, roster, other)
        out[take] = projection
    return out


@dataclass
class Pairs:
    i: np.ndarray
    j: np.ndarray
    cell: np.ndarray
    focal: np.ndarray
    day: np.ndarray
    n: np.ndarray

    def restrict(self, keep):
        return Pairs(*(v[keep] for v in vars(self).values()))

    def weights(self, by):
        _, ids = np.unique(by, return_inverse=True)
        weight = 1 / self.n
        w = weight / np.bincount(ids, weight)[ids]
        return w / len(set(ids))

    def summarize(self, value):
        w = self.weights(self.focal)
        z = self.weights(self.day)
        birds = np.unique(self.focal)
        days = np.unique(self.day)
        right = np.bincount(self.focal, weights=w * value)[birds] * len(birds)
        daily = [float(np.sum(z[self.day == d] * value[self.day == d]) * len(days)) for d in days]
        return {
            "birds": len(birds),
            "dates": len(days),
            "strata": len(set(self.cell)),
            "pairs": len(w),
            "a": len(set(self.i)),
            "c": len(set(self.j)),
            "wins": float(w @ value),
            "by_bird": right.tolist(),
            "above_half": int((right > 0.5 + 1e-12).sum()),
            "by_date": daily,
            "equal_dates": float(np.mean(daily)),
        }


def pairs(rows, roster):
    arrays = []
    for k, r in enumerate(rows):
        i, j = np.repeat(r.a, len(r.c)), np.tile(r.c, len(r.a))
        arrays.append(
            [
                i,
                j,
                np.full(len(i), k),
                np.full(len(i), np.searchsorted(roster, r.name)),
                np.full(len(i), r.day),
                np.full(len(i), len(r.c) + len(r.a)),
            ]
        )
    return Pairs(*(np.concatenate(v) for v in zip(*arrays)))


def masks(data, trials):
    t = trials
    delta = quality(data["peaks"], t.i, t.j)
    same = (delta >= 0) & (delta <= 24)
    channel = data["mic"][t.i] == data["mic"][t.j]
    margin = np.minimum(data["margin"][t.i], data["margin"][t.j])
    return {
        "channel": channel,
        "delay": same,
        "channel_and_delay": channel & same,
        "guard": margin >= 300000,
        "colony_a": np.char.startswith(t.day, "2020"),
        "colony_b": np.char.startswith(t.day, "2022"),
    }


def evaluate(pairs, projection):
    diffs = projection.sum(1)
    wins = 0.5 + 0.5 * np.sign(diffs[pairs.j] - diffs[pairs.i])
    return pairs.summarize(wins), wins


def null(p, projection, swaps, stage, fixed=False):
    """Swap the direction of every training bird's contrast and every test label."""
    out = np.empty(len(swaps))
    w = p.weights(p.focal)
    index, where = np.unique(np.r_[p.i, p.j], return_inverse=True)
    left, right = np.split(where, 2)
    v = projection[index]
    for step in range(0, len(swaps), 128):
        signs = swaps[step : step + 128]
        totals = v if fixed else v @ signs.T
        # For fixed level direction, only the test ordering can flip.
        good = np.sign(totals[right] - totals[left])
        out[step : step + len(signs)] = 0.5 + 0.5 * (w @ (good * signs[:, p.focal].T))
        stage(min(len(swaps), step + 128), len(swaps))
    return out


def pvalue(draws, observed):
    return (1 + int(np.sum(draws >= observed - 1e-12))) / (1 + len(draws))


def adjust(scores):
    keys = sorted(scores, key=lambda x: scores[x])
    vals = np.minimum(
        1, np.maximum.accumulate([scores[k] * (len(keys) - i) for i, k in enumerate(keys)])
    )
    return dict(zip(keys, vals.tolist()))


def analyze(train, codes, test, values, progress):
    report = {}
    rows = strata(train, codes)
    cases = strata(test, values)
    roster = np.unique([r.name for r in rows + cases])
    rng = np.random.default_rng(366)
    flips = rng.choice([-1.0, 1.0], size=(DRAWS, len(roster)))
    report["base"] = summary(cases)
    for number, k in enumerate([*MODEL, "quieter"]):
        if k == "background":
            tr, te = strata(train, codes, train["quiet"] >= 0), strata(test, values, test["quiet"] >= 0)
        else:
            tr, te = rows, cases
        pair = pairs(te, roster)
        proj = (
            -test["loudness"][:, None]
            if k == "quieter"
            else scores(train, test, tr, te, MODEL[k], roster)
        )
        row, wins = evaluate(pair, proj)
        samples = null(
            pair,
            proj,
            flips,
            lambda i, n, number=number: progress(i + n * number, n * 5),
            k == "quieter",
        )
        row["p"] = pvalue(samples, row["wins"])
        row["null_mean"] = float(samples.mean())
        if k == "call":
            row["checks"] = {
                k: pair.restrict(t).summarize(wins[t]) if t.any() else {"pairs": 0}
                for k, t in masks(test, pair).items()
            }
            transfer = scores(train, test, tr, te, MODEL[k], roster, other=True)
            row["transfer"] = evaluate(pair, transfer)[0]
        if k == "quieter":
            delta = test["loudness"][pair.j] - test["loudness"][pair.i]
            row["c_minus_a_db"] = float(np.dot(pair.weights(pair.focal), delta))
        report[k] = row
        print(k, row["wins"], row["p"], flush=True)
    report["holm"] = adjust({k: report[k]["p"] for k in ("background", "level", "duration", "quieter")})
    check = report["call"]["checks"]
    report["lead"] = (
        report["call"]["wins"] >= 0.60
        and report["call"]["p"] <= 0.05
        and all(check[k].get("wins", 0) > 0.5 for k in ("colony_a", "colony_b"))
    )
    return report
