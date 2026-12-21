"""Test transfer of a dimensionless, history-only timing adjustment."""

import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize
from trains import HERE, as_sequence, hooded, labeled, novel

sys.path.insert(0, str(HERE.parent / "0173-shared-tempo"))
from rhythm import aggregate, all_files, intervals, runs, save, weights


def events(d, late):
    for j in range(8, len(d)) if late else range(2, min(len(d), 8)):
        v = d[max(0, j - 7) : j]
        m = np.mean(v)
        yield v, m, np.array([1.0, len(v) - 2, v[-1] / m - 1, v[-2] / m - 1]), d[j]


def fit(g):
    # Scale by observed prefix, never by the following interval.
    points = []
    for (f, r), w in zip(g, weights(g), strict=True):
        seq = list(events(r["d"], False))
        points.extend((x, y / m - 1, w / len(seq)) for v, m, x, y in seq)
    x, y, w = map(np.array, zip(*points, strict=True))

    def loss(b):
        e = x @ b - y
        a = np.sqrt(e * e + 0.01**2)
        return w @ a, x.T @ (w * e / a)

    opt = minimize(loss, np.zeros(x.shape[1]), method="BFGS", jac=True, tol=1e-8)
    assert opt.success or np.linalg.norm(opt.jac) < 1e-5
    return opt.x


def measure(g, coefs, late=False):
    rows = []
    probes = defaultdict(list)
    decisions = 0
    for f, r in g:
        tests = defaultdict(list)
        for v, m, x, y in events(r["d"], late):
            pred = {
                "latest": v[-1],
                "mean": m,
                "recent": np.average(v, weights=0.65 ** np.arange(len(v))[::-1]),
            }
            for name, b in coefs.items():
                pred[name] = m * (1 + x @ b)
                pred[name + "_bias"] = m * (1 + x[:2] @ b[:2])
            loss = {k: abs(y - a) for k, a in pred.items()}
            for name, a in loss.items():
                tests[name].append(a)
            for a, b in [
                ("mean", "slow"),
                ("mean", "fast"),
                ("slow", "fast"),
                ("fast_bias", "fast"),
                ("mean", "fast_bias"),
                ("latest", "fast"),
                ("recent", "fast"),
            ]:
                tests[a + "_minus_" + b].append(loss[a] - loss[b])
            tests["target"].append(y)
            tests["pct_change"].append(100 * (y / m - 1))
            decisions += 1
        if tests:
            for k, v in tests.items():
                probes[k].append(np.mean(v))
            rows.append((f, r))
    return aggregate(rows, probes) | {"decisions": decisions}


def caws(files, clean=False):
    return [(f, {"d": intervals(s)}) for f, s in runs(files, 4, clean=clean, people=5)]


def fast(g):
    return list(map(as_sequence, g))


def main():
    s = all_files()
    train = caws(s["train"])
    ids = {r["rid"] for r, _ in train}
    people = {r["who"] for r, _ in train}
    dev = fast(hooded(0))
    a = fast(labeled())
    new = fast([r for r in novel() if r["grade"] == "R"])
    b = {"slow": fit(train), "fast": fit(dev)}
    out = {
        "coefficients": {k: v.tolist() for k, v in b.items()},
        "development": {"slow": len(train), "fast": len(dev)},
    }
    print(b)
    sets = {
        "hooded": fast(hooded(1)),
        "american": a,
        "archive": new,
        "american_fresh": [(r, u) for r, u in a if r["rid"] not in ids],
        "archive_fresh": [
            (r, u) for r, u in new if r["rid"] not in ids and r["who"] not in people
        ],
        "caws": caws(s["test"]),
        "caws_clean": caws(s["test"], True),
        "other_caws": caws(s["beyond"]),
    }
    for label, g in sets.items():
        for late in (
            [False, True] if label in ("hooded", "american", "archive") else [False]
        ):
            name = label + ("_late" if late else "")
            out[name] = q = measure(g, b, late)
            if "estimates" not in q:
                continue
            e = q["estimates"]
            print(
                name,
                q["n"],
                q["decisions"],
                np.round(
                    [
                        e[k][0]
                        for k in [
                            "target",
                            "pct_change",
                            "latest",
                            "mean",
                            "recent",
                            "slow",
                            "fast",
                            "fast_bias",
                        ]
                    ],
                    3,
                ),
                np.round(e["mean_minus_slow"], 3),
                np.round(e["mean_minus_fast"], 3),
            )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
