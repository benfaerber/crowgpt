"""Compare conditional stopping rules using the first inter-onset interval."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import xlogy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0147-how-early-is-count-predictable"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, summary
from forecasting import data, forecast, weights


def values(rows):
    return np.array([r["n"] for r in rows]), np.array(
        [np.diff(r["spans"][:2, 0])[0] / 100 for r in rows]
    )


def loss(y, p):
    p = np.clip(p, 1e-10, 1 - 1e-10)
    return -(xlogy(y, p) + xlogy(1 - y, 1 - p)) / np.log(2.0)


def fit(rows, at):
    sub = [r for r in rows if r["n"] >= at]
    n, t = values(sub)
    y = (n > at).astype(float)
    w = weights(sub)

    def objective(params):
        a, b = params
        prob = np.exp(-np.exp(a + b * np.log(t)))
        return np.average(loss(y, prob), weights=w)

    m = minimize_scalar(
        lambda a: objective((a, 1.0)), bounds=(-10, 6), method="bounded"
    )
    v = minimize(objective, [m.x, 1.0], bounds=[(-10, 6), (-6, 6)], method="L-BFGS-B")
    assert v.success and m.success
    return {
        "baseline": float(np.average(y, weights=w)),
        "rate": float(np.exp(m.x)),
        "fitted_rate": float(np.exp(v.x[0])),
        "exponent": float(v.x[1]),
    }


def compare(models, rows, train):
    n, t = values(rows)
    z = {key: np.zeros(len(n)) for key in ["count", "clock", "free"]}
    out = {}
    for at, model in models.items():
        valid = n >= at
        sub = [r for r in rows if r["n"] >= at]
        names = [r["who"] for r in sub]
        y = (n[valid] > at).astype(float)
        pace = t[valid]
        pred = {
            "count": np.full(len(pace), model["baseline"]),
            "clock": np.exp(-model["rate"] * pace),
            "free": np.exp(-model["fitted_rate"] * pace ** model["exponent"]),
        }
        losses = {k: loss(y, p) for k, p in pred.items()}
        for k, v in losses.items():
            z[k][valid] += v
        w = weights(sub)
        res = {
            "rows": len(sub),
            "observed_rate": np.average(y, weights=w),
            "clock_vs_count": summary(
                aggregate(names, losses["count"] - losses["clock"])
            ),
            "free_vs_clock": summary(
                aggregate(names, losses["clock"] - losses["free"])
            ),
        }
        if at in (3, 4):
            _, _, prob, truth = forecast(
                [r for r in train if r["n"] >= at], sub, at - 1, "shape_pace", True
            )
            assert np.array_equal(y, truth)
            res["acoustic_and_pace_vs_clock"] = summary(
                aggregate(names, losses["clock"] - loss(y, prob))
            )
        res["strata"] = []
        for a, b in [(0, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, np.inf)]:
            ix = (pace >= a) & (pace < b)
            if ix.any():
                res["strata"].append(
                    {
                        "min_seconds": a,
                        "rows": int(sum(ix)),
                        "observed": np.average(y[ix], weights=w[ix]),
                        "predicted": np.average(pred["clock"][ix], weights=w[ix]),
                    }
                )
        out[str(at)] = res
    who = [r["who"] for r in rows]
    _, gain, _, _ = forecast(train, rows, 2, "pace")
    out["joint"] = {
        "clock_vs_count": summary(aggregate(who, z["count"] - z["clock"])),
        "free_vs_clock": summary(aggregate(who, z["clock"] - z["free"])),
        # forecast uses global class proportions as its own baseline.
        "logistic_vs_global": summary(aggregate(who, gain)),
    }
    return out


if __name__ == "__main__":
    groups = data()
    train = groups.pop("train")
    models = {k: fit(train, k) for k in (2, 3, 4, 5)}
    print(models)
    result = {"models": models}
    for name, rows in groups.items():
        result[name] = compare(models, rows, train)
        print(name, result[name]["joint"]["clock_vs_count"])
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
