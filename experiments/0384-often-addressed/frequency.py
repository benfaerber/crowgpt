import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0380-which-listener"))
import listeners as w  # isort: skip

from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from interactions import sample


@dataclass(frozen=True)
class Event(w.Trial):
    context: int


# Sex is missing for several subjects in the study key.
FEMALE = {
    102,
    104,
    105,
    106,
    107,
    109,
    110,
    111,
    112,
    114,
    115,
    118,
    119,
    201,
    203,
    204,
    205,
    209,
    211,
    212,
    213,
    215,
    216,
    217,
    223,
    224,
    225,
    226,
    228,
    232,
}
MALE = {101, 103, 116, 207, 208, 218, 221, 231, 233}


def sex(i):
    if i in MALE:
        return "M"
    if i in FEMALE:
        return "F"
    return None


def inputs():
    labels = [tuple(map(int, r)) for r in w.read("bats/Annotations.csv")]
    counts = Counter(r[0] for r in labels)
    use = {
        r[0]: r
        for r in labels
        if counts[r[0]] == 1 and r[1] > 0 and r[2] > 0 and r[1] != r[2] and r[4:8] == (2, 2, 3, 3)
    }
    events = []
    for k, t, name, folder, ch, stamp, *raw in w.read("bats/FileInfo.csv"):
        k, t, ch = map(int, (k, t, ch))
        if k not in use or t in w.CHANNELS:
            continue
        _, a, b, c, *_, lo, hi = use[k]
        lo -= 1
        spans = [
            (max(int(i) - 1, lo), min(int(j), hi)) for i, j in zip(raw[::2], raw[1::2], strict=True)
        ]
        spans = tuple((i, j) for i, j in spans if j > i)
        if not spans or spans[0][0] + w.WINDOW > hi:
            continue
        events.append(Event(k, a, b, t, ch, stamp, folder, name, lo, hi, spans, 3, 3, c))
    prior = {s.number for s in sample()}
    by = defaultdict(list)
    for v in events:
        by[(v.treatment, v.channel, v.context)].append(v)
    selected = [m for (t, ch, c), v in sorted(by.items()) for m in w.select(v, t)]
    panel = w.setup(selected)
    assert len(selected) == 222 and len(panel["pairs"]) == 38 and len(panel["days"]) == 46
    assert {m.x.treatment for m in selected} == {9, 10}
    return [v for v in events if v.treatment in (9, 10)], prior, panel


def tallies(t, events, forward=False):
    """Count training events by week. Keep weeks with counts but no test records."""
    week = lambda d: (d - t["days"][0]) // 7
    weeks = sorted({week(w.day(v)) for v in events} | set(t["weeks"]))
    index = np.array([weeks.index(week(w.day(m.x))) for m in t["rows"]])
    V = np.zeros((len(weeks), len(index), 2), int)
    groups = defaultdict(Counter)
    for r in events:
        block = int(np.searchsorted(t["bounds"], w.day(r), side="right"))
        groups[r.treatment, r.channel, r.context, r.receiver][
            block, r.caller, weeks.index(week(w.day(r)))
        ] += 1
    for k, m in enumerate(t["rows"]):
        block = t["block"][k]
        for j, v in enumerate((m.x, m.y)):
            for (h, u, p), n in groups[v.treatment, v.channel, v.context, v.receiver].items():
                if u in (m.who, *m.pair) or h == block or (forward and h > block):
                    continue
                V[p, k, j] += n
    return V, index


def predict(t, counts, method="duration", keep=None):
    s = np.sign(counts[:, 0] - counts[:, 1])
    d = w.difference(t, w.measurements(t, method))
    result = 0.5 + 0.5 * s * np.sign(d)
    if keep is not None:
        result = np.where(keep, result, np.nan)
    if not np.isfinite(result).any():
        return {"n": 0}
    report = w.scores(t, result)
    report.update(
        {
            "count_tied": int(np.sum((s == 0) & np.isfinite(result))),
            "no_information": int(np.sum((counts.sum(1) == 0) & np.isfinite(result))),
        }
    )
    return report


def shuffled(t, rng, n):
    groups = defaultdict(list)
    for i, v in enumerate(t["files"]):
        groups[v.caller, w.day(v), v.context, v.channel, v.treatment].append(i)
    idx = np.empty((n, len(t["files"])), np.int32)
    for g in groups.values():
        idx[:, g] = np.array(g)[rng.random((n, len(g))).argsort(1)]
    return idx


def resample(t, V, index, base, rng, update):
    week_counts = V[:, :, 0] - V[:, :, 1]
    s = np.sign(week_counts.sum(0))
    matrix = np.eye(len(t["pairs"]))[t["pair"]]
    x = w.measurements(t)
    diff = w.difference(t, x)
    y = 0.5 + 0.5 * s * np.sign(diff)
    std = (matrix / matrix.sum(0)).mean(1)
    np.testing.assert_allclose(y @ std, base)
    out = {}
    total = 0
    for key in ("week", "date", "reverse", "shuffle"):
        reps = 20000 if key in ("week", "date") else 19999
        values = []
        missing = 0
        for start in range(0, reps, 1000):
            n = min(1000, reps - start)
            if key in ("week", "date"):
                N = len(t["days"]) if key == "date" else len(V)
                wt = rng.multinomial(N, np.ones(N) / N, size=n)
                signs = s if key == "date" else np.sign(wt @ week_counts)
                wgt = wt[:, t["day"] if key == "date" else index]
                wins = 0.5 + 0.5 * signs * np.sign(diff)
                score, empty = w.weighted(wins, wgt, matrix)
                missing += int(empty.sum())
            else:
                if key == "shuffle":
                    v = x[shuffled(t, rng, n)]
                    d = v[:, t["x"]] - v[:, t["y"]]
                else:
                    d = diff * rng.choice([-1, 1], (n, len(t["days"])))[:, t["day"]]
                score = (0.5 + 0.5 * s * np.sign(d)) @ std
            values.extend(score)
            total += n
            update(total, 79998, key)
        arr = np.array(values)
        assert np.isfinite(arr).all()
        out[key] = {
            "n": len(arr),
            "mean": float(arr.mean()),
            "missing_pair": missing,
            "ci": np.quantile(arr, [0.025, 0.975]).tolist(),
        }
        if key in ("reverse", "shuffle"):
            out[key]["p"] = float((1 + (arr >= base - 1e-12).sum()) / (1 + len(arr)))
    return out
