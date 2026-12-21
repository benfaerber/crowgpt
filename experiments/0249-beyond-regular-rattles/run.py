"""Two tests on blind-marked rattles, with contributor as the sampling unit."""

import json
from collections import defaultdict

import numpy as np
from rhythm import HERE, OUT, save


def groups(g, k):
    d = defaultdict(list)
    for v in g:
        d[v[k]].append(v)
    return d


def estimate(x, name="main", include_ends=False):
    t = x["timing"].get(name, [])
    if len(t) < 10:
        return
    d = np.diff(t) * 1000
    a, b = (d[:3], d[-3:]) if include_ends else (d[1:4], d[-4:-1])
    return np.array(
        [
            len(t),
            a.mean(),
            b.mean(),
            b.mean() - a.mean(),
            np.median(d),
            np.mean(np.diff(d) > 0),
            d[-1] - d[-4:-1].mean(),
        ]
    )


def test(g, k="main", ends=False):
    by = []
    files = 0
    for v in groups(g, "who").values():
        q = [a for r in v if (a := estimate(r, k, ends)) is not None]
        if q:
            by.append(np.mean(q, 0))
            files += len(q)
    if not by:
        return {"n": 0}
    x = np.stack(by)
    d = x[:, 3]
    sig = -1 if k == "reverse" else 1
    rng = np.random.default_rng(249)
    bs = d[rng.integers(0, len(d), size=(20000, len(d)))].mean(1)
    obs = d.sum() * sig
    exact = len(d) <= 18
    n = 2 ** len(d) if exact else 200000
    hits = 0
    for i in range(0, n, 4000):
        j = min(i + 4000, n)
        minus = (
            (np.arange(i, j)[:, None] >> np.arange(len(d))) % 2
            if exact
            else rng.integers(0, 2, size=(j - i, len(d)))
        )
        hits += int(np.sum((1 - 2 * minus) @ d * sig >= obs - 1e-9))
    return {
        "files": files,
        "n": len(x),
        "positive": sum(d > 0),
        "mean_n": x[:, 0].mean(),
        "early_ms": x[:, 1].mean(),
        "late_ms": x[:, 2].mean(),
        "change_ms": d.mean(),
        "median_change": np.median(d),
        "ci": np.percentile(bs, [2.5, 97.5]),
        "p": hits / n if exact else (hits + 1) / (n + 1),
        "period_ms": np.percentile(x[:, 4], [10, 25, 50, 75, 90]),
        "increases": x[:, 5].mean(),
        "last_change": x[:, 6].mean(),
    }


def duos(g):
    seen = set()
    for n, h in sorted(groups(g, "id").items()):
        v = {r["kind"]: r["timing"]["period"] for r in h if r["timing"]["period"]}
        u = h[0]["who"]
        if u in seen:
            continue
        for a, b in [("peak", "comparison"), ("first", "old")]:
            if a in v and b in v:
                seen.add(u)
                yield {"group": a, "a": v[a], "b": v[b]}


def paired(h):
    rng = np.random.default_rng(249)
    a = np.log([[r["a"], r["b"]] for r in h])
    d = np.abs(a[:, 0] - a[:, 1])
    null = np.zeros(49999)
    for group in groups(h, "group").values():
        x, y = np.log([[r["a"], r["b"]] for r in group]).T
        # A singleton stratum is unchanged in each permutation.
        idx = rng.random((len(null), len(x))).argsort(axis=1)
        null += abs(x - y[idx]).sum(1) / len(a)
    return {
        "n": len(h),
        "abs_log": d.mean(),
        "expected": null.mean(),
        "shuffle_ci": np.percentile(null, [2.5, 97.5]),
        "p": (1 + sum(null <= d.mean() + 1e-10)) / (1 + len(null)),
        "fractional_median": np.expm1(np.median(d)),
        "within_10": sum(d <= np.log(1.1)),
        "period_correlation": np.corrcoef(a.T)[0, 1],
    }


def main():
    g = json.loads((OUT / "measured.json").read_text())
    z = [r for r in g if r["kind"] == "peak"]
    h = list(duos(g))
    out = {
        "candidates": len(z),
        "frequency_found": sum(r["timing"]["period"] is not None for r in z),
        "slowing": {
            key: test(z, key)
            for key in ("main", "reverse", "weak", "strong", "lo", "hi")
        },
        "pairs": {"all": paired(h)}
        | {k: paired(v) for k, v in groups(h, "group").items()},
    }
    out["slowing"].update(
        single=test([r for r in z if not r["multi"]]),
        include_ends=test(z, ends=True),
        forward=test([r for r in z if not r["reverse"]]),
        backward=test([r for r in z if r["reverse"]]),
        unseen=test([r for r in z if not r["seen_person"]]),
        fast=test([r for r in z if (r["timing"]["period"] or 1000) < 50]),
        other=test([r for r in z if (r["timing"]["period"] or 0) >= 50]),
    )
    save(HERE / "results.json", out)
    for k, v in out["slowing"].items():
        print(k, v["n"], v.get("positive"), v.get("change_ms"), v.get("ci"), v.get("p"))
    print(out["pairs"])


if __name__ == "__main__":
    main()
