"""Predict interval timing given the next pulse occurs."""

import pickle
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0173-shared-tempo"))
from rhythm import (
    MAIN,
    OUT,
    aggregate,
    all_files,
    intervals,
    runs,
    save,
    weights,
)


def features(d):
    """Previous intervals only. No knowledge of total count."""
    m = d.mean()
    return np.array(
        [1, m, d[-1], d[-2], d[0], len(d), np.mean(abs(d - m)), d[-1] - np.median(d)]
    )


def fit(rows):
    x = []
    y = []
    w = []
    for (f, r), weight in zip(rows, weights(rows)):
        d = intervals(r)[:8]
        for j in range(2, len(d)):
            x.append(features(d[:j]))
            y.append(d[j])
            w.append(weight / (len(d) - 2))
    a = np.array(x)
    scale = np.maximum(a.std(0), 1)
    a = a / scale

    def loss(b):
        d = a @ b - y
        e = np.sqrt(d * d + 100)
        return w @ e, a.T @ (w * d / e)

    opt = minimize(loss, np.zeros(a.shape[1]), method="BFGS", jac=True)
    assert opt.success or np.linalg.norm(opt.jac) < 0.001
    return opt.x / scale


def forecast(d, b):
    m = d.mean()
    return {
        "latest": d[-1],
        "mean": m,
        "median": np.median(d),
        "recent": np.average(d, weights=0.65 ** np.arange(len(d))[::-1]),
        "trend": m + 15 * (len(d) + 1) / 2,
        "extrapolate": 2 * d[-1] - d[-2],
        "learned": features(d) @ b,
    }


def score(rows, b, prebuilt=False):
    from collections import defaultdict

    vals = defaultdict(list)
    total = 0
    for f, r in rows:
        d = r["d"] if prebuilt else intervals(r)[:8]
        errors = defaultdict(list)
        for j in [len(d) - 1] if prebuilt else range(2, len(d)):
            for k, p in forecast(d[:j], b).items():
                errors[k].append(abs(p - d[j]))
            total += 1
        for k, ee in errors.items():
            e = np.array(ee)
            vals[k].append(e.mean())
            vals[k + "_50"].append(np.mean(e <= 50))
            vals[k + "_100"].append(np.mean(e <= 100))
            vals[k + "_gain"].append(np.mean(errors["latest"] - e))
            vals[k + "_over_mean"].append(np.mean(errors["mean"] - e))
    return aggregate(rows, vals) | {"decisions": total}


def rolling(species):
    """All continuations through the next 1.1 s. Only history controls eligibility."""
    for w, rid, half, kind, t, v, ok in pickle.loads((OUT / "pulses.pkl").read_bytes()):
        if not half or kind != species:
            continue
        f = {"who": w, "rid": rid, "species": kind}
        first = 0
        for j in range(1, len(t) - 1):
            if not 30 <= t[j] - t[j - 1] <= 110:
                first = j
            if j - first < 2 or np.ptp(v[j - 2 : j + 1]) > 10 or t[j + 1] - t[j] > 110:
                continue
            yield (
                f,
                {
                    "d": np.diff(t[max(first, j - 7) : j + 2]) * 10,
                    "clean": ok[j - 2 : j + 1].all(),
                },
            )


def main():
    sets = all_files()
    b = fit(runs(sets["train"], 4))
    print("weights", b)
    out = {"coef": b.tolist()}
    for s in ["test", "raven", "beyond", "named", "recovered", "video"]:
        rows = runs(sets[s], 4, people=5)
        out[s] = score(rows, b)
        if s in ("test", "raven"):
            out[s + "_clean"] = score(runs(sets[s], 4, clean=True), b)
            out[s + "_rolling"] = score(
                list(rolling(MAIN if s == "test" else "common-raven")), b, True
            )
    for k, v in out.items():
        if not isinstance(v, dict):
            continue
        e = v["estimates"]
        print(
            k,
            v["decisions"],
            np.round(
                [
                    e[n][0]
                    for n in [
                        "latest",
                        "mean",
                        "median",
                        "recent",
                        "trend",
                        "learned",
                        "extrapolate",
                    ]
                ],
                2,
            ),
            np.round(e["learned_gain"], 1),
            np.round(e["learned_over_mean"], 1),
        )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
