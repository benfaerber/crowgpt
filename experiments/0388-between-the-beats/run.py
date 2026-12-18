"""Clock alignment in real exchanges and independent renewal trains."""

import itertools
import json
from collections import defaultdict

import coda_phase as ph
import codas as c
import numpy as np
from crowgpt.progress import Run


def coupled_sample(a, b, length):
    """Sum and count interior cosines separately for each simulation."""
    # Simulated gaps are in range. A needs neighbours at j-1 and j+2.
    offset = (a[:, -1].max() + b[:, -1].max() + 1) * np.arange(len(a))[:, None]
    idx = np.searchsorted((a + offset).ravel(), b + offset, side="right") % a.shape[1] - 1
    valid = (idx >= 1) & (idx < a.shape[1] - 2)
    i = idx.clip(0, a.shape[1] - 3)
    select = np.arange(len(a))[:, None]
    start = a[select, i]
    stop = a[select, i + 1]
    valid &= (start < b) & (b < stop) & (a[select, i + 2] <= length)
    valid[:, 0] = False
    valid[:, -1] = False
    valid[:, :-1] &= b[:, 1:] <= length
    return (np.cos(2 * np.pi * (b - start) / (stop - start)) * valid).sum(1), valid.sum(1)


def simulate(bout, rng, n):
    duration = bout.length
    if duration < 6 or len(bout.voices) < 2:
        return None
    gaps = [
        v.t - u.t for row in bout.voices.values() for u, v in itertools.pairwise(row) if c.valid(u, v)
    ]
    if not gaps:
        return None
    width = int(duration / 2) + 3
    starts = []
    for _ in bout.voices:
        period = rng.choice(gaps, (n, width))
        # Break exact ties caused by resampling the same gap repeatedly.
        period = (period + rng.uniform(-0.001, 0.001, period.shape)).clip(2, 8)
        offset = rng.random((n, 1)) * period[:, :1]
        period[:, 0] = 0
        times = period.cumsum(axis=1)
        starts.append(np.vstack((times, times + offset)))
    result = np.zeros((2, 2 * n))
    for i, a in enumerate(starts):
        for j, b in enumerate(starts):
            if i != j:
                result += np.asarray(coupled_sample(a, b, duration))
    return np.divide(*result, out=np.full(2 * n, np.nan), where=result[1] > 0).reshape((2, n))


def aggregate(a):
    return np.divide(
        np.nansum(a, axis=0),
        np.isfinite(a).sum(axis=0),
        out=np.full(a.shape[1:], np.nan),
        where=np.isfinite(a).sum(axis=0) > 0,
    )


def null(bouts, value, update, n=1000):
    rng = np.random.default_rng(3880)
    groups = defaultdict(list)
    for i, b in enumerate(bouts):
        z = simulate(b, rng, n)
        if z is not None:
            groups[b.day].append(z)
        update(i + 1, len(bouts))
    data = np.stack([aggregate(np.stack(rows)) for rows in groups.values()])
    scores = aggregate(data)
    out = {}
    for i, clock in enumerate(("common", "staggered")):
        xx = scores[i]
        out[clock] = {
            "simulations": n,
            "mean": float(xx.mean()),
            "range": np.quantile(xx, [0.025, 0.975]).tolist(),
            "at_least_observed": float((xx >= value).mean()),
            "mean_days": float(np.isfinite(data[:, i]).sum() / n),
        }
    return out


def run():
    bouts, largest, audit = c.load()
    ordinary = [b for b in bouts if b.day]
    extra = [b for b in bouts if b.day == 0]
    result = {"audit": audit}
    progress = Run("0388 Timing inside a coda exchange", ["score", "renewal"])
    with progress.stage("score") as stage:
        result["development"] = ph.configurations(ordinary, largest, 388)
        stage.update(1, 2)
        result["additional"] = ph.configurations(extra, largest, 3881)
        stage.update(2, 2)
    for k in ("development", "additional"):
        d = result[k]["main"]
        print(k, d["rows"], d.get("bouts"), d.get("cosine"), d.get("fraction_edge"), flush=True)
    m = result["development"]["main"]
    more = result["additional"]["main"]
    result["repeats"] = (
        result["development"]["passes"] and more.get("bouts", 0) >= 3 and more["cosine"]["mean"] > 0
    )
    with progress.stage("renewal") as stage:
        result["simulation"] = null(ordinary, m["cosine"]["mean"], stage.update)
    return result


if __name__ == "__main__":
    result = run()
    print(result["simulation"])
    (c.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
