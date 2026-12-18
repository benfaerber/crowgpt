"""Test the literal marks against independent location and relationship measurements."""

from marks import signs, strata, summarize_rows, summary  # isort: skip

import numpy as np
from location import quality
from rooks import SECOND
from voice import neighbors


def nearest(data, seconds=5, skip=0, same=False):
    i, j, lag = neighbors(data, seconds * SECOND)
    different = data["name"][i] != data["name"][j]
    selected = (lag > skip * SECOND) & (different != same)
    i, j, lag = i[selected], j[selected], lag[selected]
    delta = quality(data["peaks"], i, j)
    n = len(data["start"])
    ans = np.full(n, -1, dtype=int)
    diff = np.full(n, np.nan)
    # Sort first by lag magnitude then by earlier onset, using the same
    # common delay requirement for candidates on both sides of the focal.
    k = np.flatnonzero(delta >= 0)
    for h in k[np.lexsort((data["start"][i[k]], lag[k]))]:
        for a, b in ((i[h], j[h]), (j[h], i[h])):
            if ans[a] < 0:
                ans[a] = b
                diff[a] = delta[h]
    return ans, diff


def summarize(data, values, endpoint, rng):
    rows = strata(data, values, np.isfinite(endpoint))
    if not rows:
        return summary(rows)
    scores = np.array([[endpoint[s.a].mean(), endpoint[s.c].mean()] for s in rows])
    bird = summarize_rows(scores, rows)
    direction = bird[:, 1] - bird[:, 0]
    stat = direction.mean()
    n = len(bird)
    samples = rng.choice(direction, size=(20000, n)).mean(1)
    perm = signs(n) @ direction / n
    return {
        **summary(rows),
        "a_mean": float(bird[:, 0].mean()),
        "c_mean": float(bird[:, 1].mean()),
        "difference": float(stat),
        "positive": int((direction > 1e-12).sum()),
        "ties": int((np.abs(direction) <= 1e-12).sum()),
        "interval": np.quantile(samples, [0.025, 0.975]).tolist(),
        "p": float((perm >= stat - 1e-12).mean()),
        "by_bird": bird.tolist(),
    }


def partner_values(data, groups, indices):
    outcome = np.full(len(indices), np.nan)
    for i, j in enumerate(indices):
        if j < 0:
            continue
        g = groups[data["year"][i]]
        a, b = g.names.index(data["name"][i]), g.names.index(data["name"][j])
        if a in g.partners:
            outcome[i] = float(b in g.partners[a])
    return outcome


def endpoints(data, groups):
    ix, diff = nearest(data)
    out = {"available": (ix >= 0).astype(float), "partner": partner_values(data, groups, ix)}
    for k in (24, 72, 144):
        out[str(k)] = np.where(ix >= 0, diff < k, np.nan)
    for k, opts in (("repeat", {"same": True}), ("later", {"seconds": 60, "skip": 10})):
        other, delta = nearest(data, **opts)
        out[k] = np.where(other >= 0, delta < 72, np.nan)
    return out


def compare(data, groups, values):
    rng = np.random.default_rng(365)
    all_values = endpoints(data, groups)
    results = {}
    for key in ("2020", "2022", "pooled"):
        use = {j: v for j, v in values.items() if key == "pooled" or data["stem"][j].startswith(key)}
        info = summary(strata(data, use))
        row = {k: summarize(data, use, endpoint, rng) for k, endpoint in all_values.items()}
        results[key] = {"base": info, **row}
        print(key, info, {k: v for k, v in row["72"].items() if k != "by_bird"})
    primary = results["pooled"]["72"]
    results["lead"] = (
        primary["birds"] >= 10
        and primary["difference"] >= 0.15
        and primary["p"] <= 0.05
        and all(results[k]["72"].get("difference", 0) > 0 for k in ("2020", "2022"))
    )
    return results
