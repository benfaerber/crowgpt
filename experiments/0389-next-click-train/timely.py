"""One next-onset question per focal point. Local speaker numbers never enter a fit."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0388-between-the-beats")]
import codas as c  # isort: skip

from collections import Counter
from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Row:
    day: int
    bout: int
    count: int
    history: tuple
    other: tuple
    sound: tuple
    lag: float
    gap: float


def available(row, i):
    if i and c.valid(row[i - 1], row[i]):
        return row[i].t - row[i - 1].t, 1
    return 4.0, 0


def choose(bout, a):
    choices = []
    for v, row in bout.voices.items():
        if v == a.voice:
            continue
        for j, b in enumerate(row):
            lag = round(b.t - a.t, 6)
            if not j or abs(lag) > 1.5 or not c.valid(row[j - 1], b):
                continue
            last = row[j - 1]
            info = (last.t - a.t, *available(row, j - 1))
            choices.append((abs(lag), lag, v, info))
    if not choices:
        return None
    _, lag, _, info = min(choices)
    return lag, info


def start(bout, row, i):
    a = row[i]
    prev = row[i - 1]
    ready = int(a.end <= a.t + 1.5)
    sound = (prev.n, prev.duration, a.n * ready, a.duration * ready, ready)
    heard = sum(series[0].t <= a.t - 1.5 for series in bout.voices.values())
    lag, other = choose(bout, a) or (None, None)
    if lag is None:
        return None
    return Row(
        bout.day,
        bout.idx,
        len(bout.voices),
        (a.t - prev.t, *available(row, i - 1), heard),
        other,
        sound,
        lag,
        row[i + 1].t - a.t,
    )


def reverse(bout):
    return replace(
        bout,
        voices={v: tuple(replace(r, t=-r.t) for r in reversed(row)) for v, row in bout.voices.items()},
    )


def extract(bouts):
    count = Counter()
    data = []
    for b in bouts:
        for row in b.voices.values():
            for i, a in enumerate(row):
                count["all"] += 1
                if (
                    i == 0
                    or i == len(row) - 1
                    or not c.valid(row[i - 1], a)
                    or not c.valid(a, row[i + 1])
                ):
                    continue
                count["continuing"] += 1
                ex = start(b, row, i)
                if ex is not None:
                    count["observations"] += 1
                    data.append(ex)
    return data, dict(count)


def table(rows, sound=True, other=True):
    return np.array(
        [r.history + (r.other if other else ()) + (r.sound if sound else ()) + (r.lag,) for r in rows],
        float,
    )


def fit(x, y, test):
    """Standardize, fit, then return seconds and the last coefficient in raw units."""
    mean = x.mean(axis=0)
    sd = x.std(axis=0)
    scale = np.where(sd > 1e-9, sd, 1)
    z = (x - mean) / scale
    coef = np.linalg.solve(z.T @ z + 5 * np.eye(z.shape[1]), z.T @ (y - y.mean())) / scale
    return np.clip((test - mean) @ coef + y.mean(), 2, 8), float(coef[-1])


def forecast(rows, fixed=False, **kwargs):
    day = np.array([r.day for r in rows])
    x = table(rows, **kwargs)
    y = np.array([r.gap for r in rows])
    pred = np.full((len(y), 2), np.nan)
    slopes = {}
    if fixed:
        pred[:, 0] = 2 + 0.5 * x[:, 0]
        pred[:, 1] = (pred[:, 0] + 0.25 * x[:, -1]).clip(2, 8)
    else:
        for d in np.unique(day):
            test = day == d
            train = (day > 0) & ~test
            assert train.sum() > 0
            pred[test, 0], _ = fit(x[train, :-1], y[train], x[test, :-1])
            pred[test, 1], slopes[int(d)] = fit(x[train], y[train], x[test])
    assert np.isfinite(pred).all()
    return y, pred, slopes


def stats(day, bout, err, slopes, seed=389):
    if not len(day):
        return {"n": 0}
    byday = c.per_day(day, bout, err)
    values = np.stack(list(byday.values()))
    gain = c.evidence(values[:, 0] - values[:, 1], seed)
    pos = sum(x > 0 for x in gain["days"])
    return {
        "n": len(day),
        "bouts": len(set(bout)),
        "days": list(byday),
        "positive": pos,
        "slopes": [slopes[i] for i in byday if i in slopes],
        "mean_error": values.mean(0).tolist(),
        "mean_pooled": err.mean(0).tolist(),
        "median_pooled": np.median(err, axis=0).tolist(),
        "gain": gain,
        "passes": pos >= 6
        and gain["mean"] >= 0.025
        and gain["p"] <= 0.05
        and gain["ci"][0] > 0
        and bool(slopes)
        and all(slopes[i] > 0 for i in byday),
    }


def summarize(rows, **kwargs):
    y, pred, slopes = forecast(rows, **kwargs)
    day = np.array([r.day for r in rows])
    bout = np.array([r.bout for r in rows])
    err = np.abs(pred - y[:, None])
    results = {}
    for label, mask in [("main", day > 0), ("additional", day == 0)]:
        results[label] = stats(day[mask], bout[mask], err[mask], slopes)
    z = results["additional"]
    results["repeated"] = results["main"]["passes"] and z.get("bouts", 0) >= 3 and z["gain"]["mean"] > 0
    return results
