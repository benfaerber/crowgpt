"""Matched order statistics. Contrast positive means closer than shuffled."""

import json
from collections import defaultdict

import numpy as np
from sequences import consecutive, gap, stable


def summary(rows):
    if not rows:
        return {"files": 0}
    groups = defaultdict(list)
    for who, n, v in rows:
        groups[who].append(v)
    v = np.array([np.mean(g, axis=0) for g in groups.values()])
    d = v[:, -1]
    rng = np.random.default_rng(160)
    boot = rng.choice(d, (5000, len(d))).mean(1)
    return {
        "files": len(rows),
        "people": len(v),
        "pairs": sum(t[1] for t in rows),
        "means": v.mean(0).tolist(),
        "higher": int(sum(d > 1e-10)),
        "lower": int(sum(d < -1e-10)),
        "delta": [d.mean(), *np.quantile(boot, [0.025, 0.975]).tolist()],
    }


def values(s):
    return np.array(
        [
            [
                10 * np.diff(r["a"])[0],
                10 * np.diff(r["a"])[-1],
                10 * np.diff(r["a"]).mean(),
                10 * np.diff(r["rise"])[0],
                10 * (r["b"][0] - r["a"][0]),
                10 * r["w6"][0],
                r["n"],
            ]
            for r in s
        ]
    )


def evaluate(
    files, minimum=3, clean=False, counts=False, lag=1, restriction="all", permute=False
):
    store = defaultdict(list)
    rng = np.random.default_rng(161)
    null = []
    people = []
    labels = [
        "first",
        "last",
        "average",
        "rise",
        "duration",
        "loud_width",
        "count",
        "exact",
    ]
    for r in files:
        s = [x for x in r["series"] if x["n"] >= minimum and (not clean or x["clean"])]
        n = len(s)
        if n < max(3, lag + 1):
            continue
        x = values(s)
        a, b = np.triu_indices(n, 1)
        d = abs(x[a] - x[b])
        d = np.column_stack([d, d[:, -1] != 0])
        if restriction == "same_count":
            ok = d[:, 6] == 0
        elif restriction == "short":
            ok = (x[a, 6] < 10) & (x[b, 6] < 10)
        else:
            ok = np.ones(len(a), bool)
        near = ok & (b - a == lag)
        if restriction in ("consecutive", "stable", "close", "far"):
            for i in np.flatnonzero(near):
                u, v = s[a[i]], s[b[i]]
                near[i] = {
                    "consecutive": consecutive(u, v),
                    "stable": stable(u, v) and consecutive(u, v),
                    "close": gap(u, v) <= 500,
                    "far": gap(u, v) > 500,
                }[restriction]
        if not near.any() or not (ok & (b - a != lag)).any():
            continue
        baseline = d[ok].mean(0)
        observed = d[near].mean(0)
        for j, name in enumerate(labels):
            if counts != (j >= 6):
                continue
            p, q = observed[j], baseline[j]
            store[name].append(
                (
                    r["who"],
                    int(near.sum()),
                    [
                        1 - p if name == "exact" else p,
                        1 - q if name == "exact" else q,
                        q - p,
                    ],
                )
            )
        if permute:
            assert restriction == "all" and lag == 1
            j = -1 if counts else 0
            y = x[:, -1 if counts else 0]
            # Uniform random orders, one per recording on every draw.
            ix = rng.random((10000, n)).argsort(1)
            delta = abs(np.diff(y[ix], axis=1))
            if counts:
                delta = delta != 0
            null.append(baseline[j] - delta.mean(1))
            people.append(r["who"])
    result = {name: summary(rows) for name, rows in store.items()}
    if null:
        label = "exact" if counts else "first"
        from collections import Counter

        c = Counter(people)
        w = [1 / c[p] for p in people]
        obs = result[label]["delta"][0]
        result[label]["p_order"] = float(
            (1 + sum(abs(np.average(null, axis=0, weights=w)) >= abs(obs) - 1e-9))
            / 10001
        )
    return result


def run(here, groups, counts):
    res = {}
    for pop, files in groups:
        min_n = 2 if counts else 3
        sub = {"main": evaluate(files, min_n, counts=counts, permute=True)}
        if pop in ("train", "test"):
            for key, opts in [
                ("clean", {"clean": True}),
                ("skip", {"lag": 2}),
                ("more", {"minimum": min_n + 1}),
            ] + [
                (f, {"restriction": f})
                for f in [
                    "consecutive",
                    "stable",
                    "short" if counts else "same_count",
                    "close",
                    "far",
                ]
            ]:
                sub[key] = evaluate(
                    files, **({"minimum": min_n, "counts": counts} | opts)
                )
        res[pop] = sub
        for name, g in sub.items():
            v = g.get("exact" if counts else "first")
            if v:
                print(
                    pop,
                    name,
                    v["files"],
                    v["people"],
                    np.round(v["means"][:2] + v["delta"], 4),
                    v.get("p_order", ""),
                )
    (here / "results.json").write_text(
        json.dumps(res, indent=2, allow_nan=False) + "\n"
    )
