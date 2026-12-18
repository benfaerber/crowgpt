"""Descriptive tests motivated by a peak in the integer-second grid."""

from replies import HERE, load, np, projection, randomize, refit, subset  # isort: skip

import json


def compare(t, p, y):
    """Adjusted effects for many changing treatment vectors and outcomes."""
    v = t @ p
    scale = (v * v).sum(axis=1)
    return (v * y).sum(1) / np.where(scale > 1e-10, scale, np.nan)


def peak(d, grid, keys, rng, n=19999):
    t = d["label"] == "A"
    p = projection(d["dist"], *(d[k] for k in keys)) if keys else projection(d["dist"], np.ones(len(t)))
    groups = d[keys[0]] if keys else np.zeros(len(t))
    shuffled = randomize(t, groups, rng, n)
    outcomes = (d["time"][:, None] <= grid).astype(float)
    observed = refit(p, t, outcomes)
    top = refit(p, shuffled, outcomes).max(1)
    return {
        "time": float(grid[observed.argmax()]),
        "maximum": float(observed.max()),
        "at_eight": float(refit(p, t, d["time"] <= 8)),
        "p": float((1 + (top >= observed.max() - 1e-10).sum()) / (1 + n)),
    }


def omission(d, k):
    rates = []
    for active in np.unique(d[k]):
        m = subset(d, d[k] != active)
        p = projection(m["dist"], m["date"])
        rates.append(float(refit(p, m["label"] == "A", m["time"] <= 8)))
    return {"lowest": min(rates), "highest": max(rates), "count": len(rates)}


def cutoff_choices(time, p, t):
    """Training curve changes only at seconds containing responses."""
    grid = np.unique(np.r_[1, 180, np.ceil(time[np.isfinite(time)])])
    y = (time[:, None] <= grid[None, :]).astype(float)
    v = t @ p
    den = (v * v).sum(1)
    # Denominator constant over the curve. At zero gain use the full window.
    numer = v @ y
    choice = grid[np.argmax(numer >= numer.max(1, keepdims=True) - 1e-10, axis=1)]
    return np.where((den <= 1e-10) | (numer.max(1) <= 1e-10), 180, choice)


def leave_out(d, t):
    day, origin = d["date"], d["merged"]
    out = np.zeros(t.shape, dtype=int)
    sizes = []
    for a, b in sorted(set(zip(day, origin))):
        keep = (day != a) & (origin != b)
        target = (day == a) & (origin == b)
        sizes.append(int(keep.sum()))
        p = projection(d["dist"][keep], day[keep])
        out[:, target] = cutoff_choices(d["time"][keep], p, t[:, keep])[:, None]
    assert np.all((out >= 1) & (out <= 180))
    return out, [min(sizes), max(sizes)]


def transfer(d, rng, n=4999):
    t = d["label"] == "A"
    z = np.vstack([t, randomize(t, d["date"], rng, n)])
    seconds, sizes = leave_out(d, z)
    p = projection(d["dist"], d["date"])
    responded = seconds >= d["time"][None, :]
    scores = compare(z, p, responded)
    null = scores[1:]
    assert np.isfinite(scores[0])
    cutoff = seconds[0]
    return {
        "training_rows": sizes,
        "choices": {int(i): int((cutoff == i).sum()) for i in np.unique(cutoff)},
        "adjusted": float(scores[0]),
        "counts": counts(d, responded[0]),
        "p": float((1 + np.sum(~np.isfinite(null) | (null >= scores[0] - 1e-10))) / (n + 1)),
    }


def counts(d, responded):
    return {
        k: {"replies": int(responded[d["label"] == k].sum()), "trials": int((d["label"] == k).sum())}
        for k in ("A", "B", "C")
    }


def check(d):
    rng = np.random.default_rng(377)
    grid = np.arange(1, 181)
    result = {"at_eight": counts(d, d["time"] <= 8)}
    main = json.loads((HERE / "results.json").read_text())
    result["date"] = peak(d, grid, ("date",), rng)
    np.testing.assert_allclose(result["date"]["p"], main["curve"]["p_for_maximum"])
    p, q = result["date"]["p"], main["primary"]["p"]
    assert p <= q
    result["holm_two"] = {"integer": min(1, 2 * p), "minute": min(1, max(q, 2 * p))}
    result["exact_times"] = peak(d, np.unique(d["time"][np.isfinite(d["time"])]), ("date",), rng)
    result["date_origin"] = peak(d, grid, ("date", "merged"), rng)
    result["origin"] = peak(d, grid, ("merged",), rng)
    result["distance_only"] = peak(d, grid, (), rng)
    result["omit_date"] = omission(d, "date")
    result["omit_origin"] = omission(d, "merged")
    result["transfer"] = transfer(d, rng)
    near = d["dist"] < np.median(d["dist"])
    result["median_m"] = round(float(np.median(d["dist"]) ** 2), 6)
    for k, use in [("below", near), ("at_or_above", ~near)]:
        result[k] = counts(subset(d, use), d["time"][use] <= 8)
    return result


if __name__ == "__main__":
    result = check(load())
    (HERE / "followup.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result)
