"""Search for a direction of time in consecutive bursts of sound."""

import itertools

import numpy as np
from calls import project
from micro import RATE, trace
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

GAP = 0.75
MIN = 5
MAXHZ = 420
MINHZ = 245


def db(v):
    return 10 * np.log10(v + 1e-12)


def split(i, gap):
    return (
        [] if not len(i) else np.split(i, np.flatnonzero(np.diff(i) > RATE * gap) + 1)
    )


def baseline(y, dur=15):
    n = int(dur * RATE)
    a = np.arange(0, len(y), n)
    v = np.array([np.percentile(y[i : i + n], 20) for i in a])
    return np.interp(np.arange(len(y)), a + n / 2, v)


def traces(k):
    r, x = project(k), trace(k)
    t = x["t"]
    level = gaussian_filter1d(db(x["e"][:, 3:6].sum(1)), 3)
    near = np.interp(t, r["t"], maximum_filter1d(r["reviewed"], 5))
    return x | {"level": level, "noise": baseline(level), "near": near}


def segments(x, threshold=7, gap=0.06, minlen=0.095):
    keep = x["level"] - x["noise"] > threshold
    g = split(np.flatnonzero(keep), gap)
    return [
        v
        for v in g
        if RATE * minlen <= len(v) < RATE * 2
        and x["level"][v].max() < -29
        and x["near"][v].max() > 0
    ]


def pitch(x, v, conf=0.15):
    p = x["pitch"][v]
    u = p[(p > MINHZ) & (p < MAXHZ) & (x["conf"][v] > conf)]
    return np.median(u) if len(u) >= 5 else np.nan


def features(x, g):
    a = np.array([v[0] for v in g]) / RATE
    b = np.array([v[-1] + 1 for v in g]) / RATE
    d = {
        "start": a,
        "end": b,
        "gap": np.r_[np.inf, a[1:] - b[:-1]] if len(g) else a,
        "length": b - a,
        "mean": np.array([x["level"][v].mean() for v in g]),
        "peak": np.array([x["level"][v].max() for v in g]),
        "score": np.array([x["near"][v].max() for v in g]),
        "snr": np.array([(x["level"][v] - x["noise"][v]).mean() for v in g]),
        "pitch": np.array([pitch(x, v) for v in g]),
        "tight": np.array([pitch(x, v, 0.22) for v in g]),
        "on": np.array([pitch(x, v[: len(v) // 2]) for v in g]),
        "off": np.array([pitch(x, v[len(v) // 2 :]) for v in g]),
        "conf": np.array([x["conf"][v].mean() for v in g]),
    }
    d["fall"] = d["off"] - d["on"]
    energy = x["e"]
    wt = energy[:, 3:6].sum(1)
    d["upper"] = np.array([db(energy[v, 4].mean()) - db(wt[v].mean()) for v in g])
    return d


def runs(d, gap=GAP, m=MIN):
    c = np.split(np.arange(len(d["gap"])), np.flatnonzero(d["gap"][1:] > gap) + 1)
    return [
        v
        for v in c
        if len(v) >= m
        and np.isfinite(d["pitch"][v]).sum() >= m
        and d["score"][v].max() > 1
    ]


def partitions(d, g, dist=30):
    if not g:
        return []
    jumps = [d["start"][b[0]] - d["end"][a[-1]] > dist for a, b in itertools.pairwise(g)]
    return np.split(np.arange(len(g)), np.flatnonzero(jumps) + 1)


def ordering(x, keep=None):
    i, j = np.triu_indices(len(x), 1)
    m = np.isfinite(x[i] + x[j])
    if keep is not None:
        m &= keep[i, j]
    return 0.5 + 0.5 * np.sign(x[j[m]] - x[i[m]]).mean() if m.any() else np.nan


def avg(x):
    z = np.asarray(x)
    u = z[np.isfinite(z)]
    return u.mean() if len(u) else np.nan


def diff(x):
    i = len(x) // 2
    return avg(x[-i:]) - avg(x[:i]) if i else np.nan


def block_mean(b, values):
    return np.array([avg(np.asarray(values)[v]) for v in b])


def ranks(d, g, b, key="pitch"):
    return block_mean(b, [ordering(d[key][v]) for v in g])


def result(d, g, b):
    return {
        "runs": len(g),
        "clusters": len(b),
        "bursts": sum(map(len, g)),
        "pitch_count": sum(np.isfinite(d["pitch"][v]).sum() for v in g),
        "ranks": ranks(d, g, b),
        "shift_hz": block_mean(b, [diff(d["pitch"][v]) for v in g]),
        "fall_hz": block_mean(b, [avg(d["fall"][v]) for v in g]),
    }


if __name__ == "__main__":
    x = traces(1)
    d = features(x, segments(x))
    g = runs(d)
    b = partitions(d, g)
    print(len(d["start"]), result(d, g, b))
    for v in g:
        print(round(d["start"][v[0]], 1), len(v), d["pitch"][v])
