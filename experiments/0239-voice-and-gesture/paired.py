"""Paired contrasts with the uploader, never a patch, as replication unit."""

from windows import NAMES, SPAN

# isort: split
import numpy as np
from marked import by
from scipy.stats import binomtest

SEED = 239


def flips(x, seed=SEED, mc=250000):
    """One sided, tie inclusive. Exact through twenty clusters."""
    x = np.asarray(x, float)
    n = len(x)
    assert np.isfinite(x).all() and n > 0
    rng = np.random.default_rng(seed)
    exact = n <= 20
    total = 2**n if exact else mc
    hits = 0
    tol = 1e-10 * max(1.0, np.abs(x).sum())
    for i in range(0, total, 8192):
        stop = min(total, i + 8192)
        if exact:
            minus = (np.arange(i, stop)[:, None] >> np.arange(n)) % 2
        else:
            minus = rng.integers(0, 2, size=(stop - i, n))
        # A sign-flipped sum >= the observed sum iff flipped entries sum <= 0.
        hits += int(np.sum(minus @ x <= tol))
    return hits / total if exact else (hits + 1) / (total + 1)


def holm(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    v = np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1))
    return np.minimum(1, v[np.argsort(order)])


def bootstrap(x, seed=SEED, rep=20000):
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    bs = x[rng.integers(0, len(x), (rep, len(x)))].mean(1)
    return np.percentile(bs, [2.5, 97.5], axis=0)


def paired_stats(d, hypothesis=True):
    d = np.asarray(d)
    hi, lo = np.sum(d > 1e-10), np.sum(d < -1e-10)
    out = {
        "n": len(d),
        "wins": hi,
        "losses": lo,
        "mean": np.mean(d),
        "median": np.median(d),
        "ci": bootstrap(d),
    }
    if len(d) > 1:
        leave = (np.sum(d) - d) / (len(d) - 1)
        out["leave_one_range"] = [np.min(leave), np.max(leave)]
    if hypothesis:
        out.update(
            p=flips(d),
            sign_p=binomtest(hi, hi + lo, alternative="greater").pvalue
            if hi + lo
            else 1.0,
        )
    return out


def compare(x, y):
    return np.array(
        [
            np.mean(x, 0),
            np.mean(y, 0),
            np.mean(x, 0) - np.mean(y, 0),
            np.mean(0.5 + 0.5 * np.sign(x[:, None] - y[None, :]), (0, 1)),
        ]
    )


def level_match(x, y, caliper=1.0):
    # All cross-condition pairs within 1 dB, equally weighted within clip.
    i, j = np.where(np.abs(x[:, None, -1] - y[None, :, -1]) <= caliper)
    if min(len(np.unique(i)), len(np.unique(j))) < 4:
        return
    a, b = x[i], y[j]
    return np.array(
        [a.mean(0), b.mean(0), (a - b).mean(0), (0.5 + 0.5 * np.sign(a - b)).mean(0)]
    )


def select(r, condition, margin=0.0, centers=False):
    t = r["t"]
    keep = np.zeros(len(t), bool)
    pad = (0 if centers else SPAN / 2) + margin
    for a, b in r[condition]:
        keep |= (t + SPAN / 2 >= a + pad - 1e-7) & (t + SPAN / 2 <= b - pad + 1e-7)
    return keep


def indices(r, margin=0.0):
    return [np.flatnonzero(select(r, k, margin)) for k in ["active", "inactive"]]


def contrasts(g, margin=0.0, matched=False):
    results = []
    for r in g:
        if not r["paired"] or r["missing"]:
            continue
        i, j = indices(r, margin)
        if min(len(i), len(j)) < 4:
            continue
        stat = level_match if matched else compare
        vals = stat(r["s"][i], r["s"][j])
        if vals is not None:
            results.append(r | {"i": i, "j": j, "values": vals})
    return results


def units(z, key="values"):
    return np.stack(
        [np.mean([v[key] for v in h], 0) for h in by(z, "uploader").values()]
    )


def summary(z, hypothesis=False, adjust=None):
    if not z:
        return {"clips": 0}
    val = units(z)
    result = {"clips": len(z), "uploaders": len(val)}
    for k, name in enumerate(NAMES):
        a, b, d, auc = val[:, :, k].T
        result[name] = paired_stats(d, hypothesis) | {
            "active": np.mean(a),
            "inactive": np.mean(b),
            "rank": np.mean(auc),
            "rank_ci": bootstrap(auc),
        }
    if adjust:
        p = holm([result[name]["p"] for name in adjust])
        for k, name in enumerate(adjust):
            result[name]["p_holm"] = p[k]
    return result


def phase(z):
    """Keep whole patches intact. Circularly shift all marks in each local score track."""
    if not z:
        return {}
    rng = np.random.default_rng(SEED)
    lags = np.arange(-40, 41, 2)
    sim = []
    for group in by(z, "uploader").values():
        group_mean = []
        for v in group:
            x = v["s"]
            delta = np.zeros(len(x))
            delta[v["i"]] = 1 / len(v["i"])
            delta[v["j"]] = -1 / len(v["j"])
            # All circular offsets via correlation. Positive offset samples later sound.
            f = np.fft.rfft(x, axis=0) * np.fft.rfft(delta).conj()[:, None]
            diffs = np.fft.irfft(f, n=len(x), axis=0)
            np.testing.assert_allclose(diffs[0], v["values"][2], atol=1e-7)
            group_mean.append(
                np.vstack(
                    [diffs[lags % len(x)], diffs[rng.integers(0, len(x), size=20000)]]
                )
            )
        sim.append(np.mean(group_mean, 0))
    pooled = np.mean(sim, 0)
    obs = pooled[len(lags) // 2]
    null = pooled[len(lags) :]
    return {
        "lag_seconds": lags / 10,
        "scores": {
            name: {
                "means": pooled[: len(lags), k],
                "aligned": obs[k],
                "best_offset_s": lags[np.argmax(pooled[: len(lags), k])] / 10,
                "null_ci": np.percentile(null[:, k], [2.5, 97.5]),
                "p": (1 + np.sum(null[:, k] >= obs[k] - 1e-9)) / (len(null) + 1),
            }
            for k, name in enumerate(NAMES)
        },
    }
