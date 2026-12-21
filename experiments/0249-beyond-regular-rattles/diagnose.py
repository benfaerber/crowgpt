"""Check for loops within recordings and examine widely separated repeats."""

import json

import numpy as np
from run import duos, groups, paired
from scipy.signal import correlate

# isort: split
from matches import band, norms
from rhythm import FS, HERE, OUT, F, catalog, save


def excerpt(x, row):
    i, j = round(row["a"] * FS), round(row["b"] * FS)
    assert 0 <= i < j <= len(x)
    return i, j


def scan(x, a, b):
    mid = sum(a) // 2
    size = min(FS // 4, (a[1] - a[0]) // 2)
    left, right = max(0, b[0] - FS // 2), b[1] + FS // 2
    q = x[mid - size : mid + size]
    q = q - q.mean()
    v = x[left:right]
    z = correlate(v, q, "valid", method="fft") / norms(v, len(q)) / np.linalg.norm(q)
    ii = np.arange(len(z)) + left
    if a == b:
        assert abs(z[mid - size - left] - 1) < 1e-5
    else:
        z = z[(ii + len(q) <= a[0]) | (ii >= a[1])]
    return float(np.max(abs(z)))


def inspect(g):
    src = {r["id"]: r for r in catalog()}
    seen = set()
    pairs = []
    for n, h in sorted(groups(g, "id").items()):
        u = h[0]["who"]
        v = {r["kind"]: r for r in h if r["timing"]["period"]}
        if u in seen:
            continue
        for a, b in [("peak", "comparison"), ("first", "old")]:
            if a not in v or b not in v:
                continue
            seen.add(u)
            x = band(src[n]).astype("d")
            y = excerpt(x, v[a])
            z = excerpt(x, v[b])
            assert max(z[0], y[0]) >= min(y[1], z[1])
            for w in (y, z):
                assert scan(x, w, w) > 0.99999
            sim = max(scan(x, y, z), scan(x, z, y))
            pairs.append(
                {
                    "group": a,
                    "a": v[a]["timing"]["period"],
                    "b": v[b]["timing"]["period"],
                    "delay": abs(sum(y) - sum(z)) / (2 * FS),
                    "sim": sim,
                    "seen": v[a]["seen_person"],
                    "both": min(len(v[k]["timing"]["main"]) for k in (a, b)),
                    "cycles": min(
                        (v[k]["b"] - v[k]["a"]) * 1000 / v[k]["timing"]["period"]
                        for k in (a, b)
                    ),
                }
            )
    assert [{k: r[k] for k in ("group", "a", "b")} for r in pairs] == list(duos(g))
    return pairs


def report(h):
    if len(h) < 2:
        return {"n": len(h)}
    d = np.abs(np.log([r["a"] / r["b"] for r in h]))
    rng = np.random.default_rng(249)
    samples = d[rng.integers(0, len(h), size=(20000, len(h)))]
    expected = 0
    for v in groups(h, "group").values():
        x, y = np.log([[r["a"], r["b"]] for r in v]).T
        expected += np.sum(abs(x[:, None] - y[None, :]) <= np.log(1.1)) / len(v)
    return paired(h) | {
        "median_ci": np.percentile(np.expm1(np.median(samples, 1)), [2.5, 97.5]),
        "within_10_expected": expected,
        "within_10_ci": np.percentile((samples <= np.log(1.1)).mean(1), [2.5, 97.5]),
    }


def main():
    g = json.loads((OUT / "measured.json").read_text())
    with F.Run("0249 sound copies", ["check"]).stage("check") as stage:
        h = inspect(g)
        stage.update(len(h), len(h))
    clean = [r for r in h if r["sim"] < 0.65]
    results = {
        "n": len(h),
        "max_sim": max(r["sim"] for r in h),
        "delays": np.percentile([r["delay"] for r in h], [0, 25, 50, 75, 100]),
        "without_links": report(clean),
        "at_least": {
            str(k): report([r for r in clean if r["delay"] >= k]) for k in [5, 15, 30]
        },
        "unseen": report([r for r in clean if not r["seen"]]),
        "eight_measured": report([r for r in clean if r["both"] >= 8]),
        "eight_cycles": report([r for r in clean if r["cycles"] >= 8]),
    }
    save(HERE / "checks.json", results)
    save(OUT / "checks.json", h)
    print((HERE / "checks.json").read_text())


if __name__ == "__main__":
    main()
