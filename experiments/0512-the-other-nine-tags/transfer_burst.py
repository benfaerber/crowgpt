import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0511-sound-and-vibration"))
import vibration as vib  # isort: skip

import numpy as np

mo = vib.mo
tc = vib.tc
Run = vib.Run
RATE = vib.RATE

ADULT = (5, 6, 7, 9)
CHICK = (1, 2, 3, 4, 10)
DEV = 8


def prepare():
    from concurrent.futures import ThreadPoolExecutor, as_completed

    with Run("0512 Nine microphones", ["filter"]).stage("filter") as st:
        files = (*ADULT, *CHICK)
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(vib.features, i - 1) for i in files]
            for k, f in enumerate(as_completed(jobs)):
                f.result()
                st.update(k + 1, len(files))


from itertools import combinations

from scipy.optimize import linear_sum_assignment


def burst(x):
    """Index by center frame, use only centers with 15 frames clear of the ends."""
    y = np.log(np.maximum(np.asarray(x, float), 1e-11))
    smooth = np.convolve(y, np.ones(7) / 7, "same")
    return np.roll(smooth, -1) - 0.5 * (np.roll(smooth, 9) + np.roll(smooth, -11))


def info(series, start):
    n = np.rint(start * RATE).astype(int)
    assert n.min() > 214 and n.max() + 214 < len(series)
    b = burst(series)
    return b[n[:, None] + mo.SHIFTS]


def grouped(v, g):
    return np.stack([v[g == k].mean(0) for k in np.unique(g)])


def avg(v):
    return float(v.mean()) if len(v) else None


def subset(y, keep):
    return {"n": int(keep.sum()), "score": avg(y[keep])}


def summaries(a, b):
    return {"a": avg(a), "b": avg(b), "diff": float(a.mean() - b.mean()) if len(a) and len(b) else None}


def shuffle(z, g, draws=99999):
    n = len(g)
    counts = np.bincount(g)
    q = z[:, mo.MID].mean()
    w = grouped(z, g)
    rng = np.random.default_rng(512)
    v = np.zeros(draws)
    for u, k in zip(w, counts, strict=True):
        v += rng.choice(u, draws) * k / n
    return {
        "mean": float(q),
        "ratio": float(np.exp(q)),
        "null_median": float(np.median(v)),
        "draws": draws + 1,
        "tail": int(1 + (v >= q - 1e-12).sum()),
        "event_rank": float(mo.ranks(z).mean()),
        "group_rank": float(mo.ranks(w).mean()),
        "group_scores": w[:, mo.MID].tolist(),
        "counts": counts.tolist(),
    }


def samples(v, n, maxlen):
    return np.mean(v[max(0, n) : min(len(v), maxlen)].astype(float) ** 2) if n < maxlen else np.nan


def events(i):
    x = vib.features(i - 1)
    marks = tc.read_calls(tc.paths()[0][i - 1])
    keep = np.array([k == "POS" and a > 4.3 and a < 3595.7 for a, b, k in marks])
    mes = np.array([t[:2] for t in marks])
    t = mes[:, 0]
    ends = mes[:, 1]
    left = (t - np.r_[-np.inf, ends[:-1]])[keep]
    right = (np.r_[t[1:], np.inf] - ends)[keep]
    pos = mes[keep]
    t = pos[:, 0]
    g = mo.group_by(t, 20)
    n = np.rint(pos * RATE).astype(int)
    q = np.array([samples(x["700-3200"], a, max(a + 1, b)) for a, b in n])
    level = 10 * np.log10(np.maximum(q, 1e-20))
    assert np.isfinite(level).all()
    clips = np.array([np.sum(x["clips"][a - 12 : max(a + 15, b)]) for a, b in n])
    return x, pos, g, level, left, right, clips, sum(m[-1] == "POS" for m in marks)


def hour(i):
    x, pos, g, level, left, right, clips, total = events(i)
    t = pos[:, 0]
    z = info(x[vib.FAST], t)
    y = z[:, mo.MID]
    duration = pos[:, 1] - t
    loud = np.median(level)
    broad = np.minimum(left, right) >= 0.24
    isolated = np.r_[True, np.diff(t) > 0.75] & np.r_[np.diff(t) > 0.75, True]
    out = {
        "total": int(total),
        "n": len(t),
        "groups": int(g.max() + 1),
        "duration": np.quantile(duration, [0.1, 0.5, 0.9]).tolist(),
        "level": np.quantile(level, [0.1, 0.5, 0.9]).tolist(),
        "max_impulse": float(y.max()),
        "min_impulse": float(y.min()),
        "median": float(np.median(y)),
        "main": shuffle(z, g),
        "balanced": avg(grouped(y, g)),
        "no_clips": subset(y, clips == 0),
        "first": subset(y, np.r_[True, np.diff(g) > 0]),
        "gap": subset(y, broad),
        "sparse": subset(y, isolated),
        "quiet": subset(y, level < loud),
        "loud": subset(y, level >= loud),
        "trim": avg(np.sort(y)[int(0.1 * len(y)) : len(y) - int(0.1 * len(y))]),
        "bands": {k: avg(info(s, t)[:, mo.MID]) for k, s in x.items() if "-" in k},
    }
    cov = np.stack([duration, level, np.clip(left, 0, 0.6), np.clip(right, 0, 0.6)], axis=1)
    return out, (cov, y, np.full(len(y), i))


def match(adults, chicks, tol=(0.1, 6, 0.2, 0.2)):
    a, y, i = adults
    b, z, j = chicks
    d = np.abs(a[:, None] - b) / tol
    # Maximum cardinality under calipers, then minimum squared distance.
    cost = np.sum(d * d, axis=-1)
    cost[(d > 1).any(2)] = 1 + 4 * min(cost.shape)
    p, q = linear_sum_assignment(cost)
    k = cost[p, q] <= 4
    p, q = p[k], q[k]
    return {
        "n": len(p),
        **summaries(y[p], z[q]),
        "wins": int((y[p] > z[q]).sum()),
        "a_counts": np.bincount(i[p], minlength=11)[1:].tolist(),
        "b_counts": np.bincount(j[q], minlength=11)[1:].tolist(),
        "a_mean": a[p].mean(0).tolist() if len(p) else None,
        "b_mean": b[q].mean(0).tolist() if len(p) else None,
        "by_adult": {k: summaries(y[p][i[p] == k], z[q][i[p] == k]) for k in ADULT},
    }


def combined(dataset, keys):
    return tuple(np.concatenate(col, axis=0) for col in zip(*(dataset[k] for k in keys), strict=True))


def allocation(x):
    a = np.array([x[k] for k in ADULT])
    b = np.array([x[k] for k in CHICK])
    obs = float(a.mean() - b.mean())
    y = np.r_[a, b]
    alt = []
    for cases in combinations(range(len(y)), len(a)):
        u = y[list(cases)].sum()
        alt.append(u / len(a) - (y.sum() - u) / len(b))
    per_bird = np.array([b[:2].mean(), b[2:4].mean(), b[4]])
    per_site = np.array([b[:4].mean(), b[4]])
    return {
        **summaries(a, b),
        "n": len(alt),
        "tail": int(sum(v >= obs - 1e-12 for v in alt)),
        "a_positive": int((a > 0).sum()),
        "b_positive": int((b > 0).sum()),
        "wins": int((a[:, None] > b).sum()),
        "per_bird": summaries(a, per_bird),
        "per_site": summaries(a, per_site),
    }


def main():
    r = {}
    dataset = {}
    with Run("0512 Adult and chick onsets", ["score"]).stage("score") as st:
        for i in range(1, 11):
            r[i], dataset[i] = hour(i)
            st.update(i, 11)
        test = allocation({k: v["main"]["mean"] for k, v in r.items()})
        extra = {k: allocation({i: v["bands"][k] for i, v in r.items()}) for k in r[1]["bands"]}
        extra.update(
            {k: allocation({i: v[k] for i, v in r.items()}) for k in ("balanced", "median", "trim")}
        )
        extra.update(
            {
                k: allocation({i: v[k]["score"] for i, v in r.items()})
                for k in ("first", "quiet", "loud", "no_clips")
                if all(v[k]["n"] for v in r.values())
            }
        )
        a = combined(dataset, ADULT)
        b = combined(dataset, CHICK)
        out = {
            "hours": r,
            "primary": test,
            "passes": test["a_positive"] == 4 and test["tail"] <= 0.05 * test["n"] and test["diff"] > 0,
            "contrasts": extra,
            "match": match(a, b),
            "close": match(a, b, (0.05, 3, 0.1, 0.1)),
        }
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
        return out
