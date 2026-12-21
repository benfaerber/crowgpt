"""Only use what has already ended or begun by the specified onset."""

import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0260-cued-and-natural-timing"))
from durations import by, cohort, save, sequences

# isort: split
from subjects import Run, paired_stats, trains

__all__ = [
    "HERE",
    "Run",
    "by",
    "cases",
    "cohort",
    "compare",
    "fit",
    "gain",
    "inputs",
    "matches",
    "paired_stats",
    "save",
    "sequences",
    "trains",
    "weights",
]

MODELS = {
    "time": ["mean", "squared"],
    "change": ["mean", "squared", "change"],
    "width": ["mean", "squared", "width"],
    "gap_change": ["mean", "squared", "gap_change"],
    "width_change": ["mean", "squared", "width_change"],
    "both": ["mean", "squared", "width", "change", "width_change"],
    "timing_width": ["mean", "squared", "width", "change"],
}


def inputs(on, off):
    # Last onset is known, the end of that call is still unseen.
    assert len(on) == len(off) + 1 and len(off) >= 2
    t = 1000 * np.diff(on)
    w = 1000 * (off - on[:-1])
    gap = t - w
    mean = np.mean(t)
    return {
        "mean": mean,
        "squared": mean**2,
        "width": w.mean(),
        "change": t[-1] - t[0],
        "width_change": w[-1] - w[0],
        "gap_change": gap[-1] - gap[0],
        "first": t[0],
        "last": t[-1],
        "longest": np.max(gap),
    }


def cases(h, k=3, ahead=0, reverse=False):
    v = []
    for r in h:
        if len(r["on"]) < k + ahead:
            continue
        if reverse:
            on, off = -r["off"][::-1], -r["on"][::-1]
        else:
            on, off = r["on"], r["off"]
        z = inputs(on[:k], off[: k - 1])
        v.append(
            {
                "bird": r["bird"],
                "file": r["file"],
                "date": r["date"],
                "end": int(len(on) == k + ahead),
                **z,
            }
        )
    return v


def weights(v):
    g = by(v, "bird")
    sizes = {
        (r[0]["bird"], r[0]["file"]): len(r) for r in by(v, "bird", "file").values()
    }
    files = {i: len(by(z, "file")) for i, z in g.items()}
    w = np.array([1 / (files[r["bird"]] * sizes[r["bird"], r["file"]]) for r in v])
    assert np.isclose(w.sum(), len(g))
    return w * len(v) / w.sum()


def fit(train, test, model):
    fields = MODELS[model]
    x, z = [np.array([[r[k] for k in fields] for r in g]) for g in (train, test)]
    y = np.array([r["end"] for r in train])
    w = weights(train)
    scaler = StandardScaler().fit(x, sample_weight=w)
    m = LogisticRegression(C=1.0, max_iter=2000, tol=1e-9).fit(
        scaler.transform(x), y, sample_weight=w
    )
    return m.decision_function(scaler.transform(z)), {
        "base": m.intercept_[0],
        "features": dict(zip(fields, m.coef_[0], strict=True)),
        "center": scaler.mean_,
        "scale": scaler.scale_,
    }


def log2score(logit, y):
    return -np.logaddexp(0, (1 - 2 * y) * logit) / np.log(2)


def means(v, a):
    w = weights(v)
    groups = by(
        [{"bird": r["bird"], "a": x, "w": s} for r, x, s in zip(v, a, w, strict=True)],
        "bird",
    )
    return np.stack(
        [
            np.average([r["a"] for r in z], axis=0, weights=[r["w"] for r in z])
            for z in groups.values()
        ]
    )


def gain(v, a, b):
    return paired_stats(means(v, b - a), False)


def matches(v, block=False, tol=50, key="change"):
    pairs = []
    for h in by(v, *(["bird"] if block else ["bird", "file"])).values():
        a, b = ([r for r in h if r["end"] == val] for val in [1, 0])
        if min(len(a), len(b)) < 1:
            continue
        i, j = np.where(
            abs(np.subtract.outer([r["mean"] for r in a], [r["mean"] for r in b]))
            <= tol + 1e-8
        )
        if len(i) == 0:
            continue
        delta = np.array([a[u][key] - b[t][key] for u, t in zip(i, j, strict=True)])
        pairs.append(
            {
                "bird": h[0]["bird"],
                "file": h[0]["file"],
                "n": len(i),
                "rank": np.mean(0.5 + 0.5 * np.sign(np.round(delta, 4))),
                "diff": np.mean(delta),
            }
        )
    if not pairs:
        return {"n": 0}
    g = by(pairs, "bird")
    return {
        "n": sum(r["n"] for r in pairs),
        "groups": len(pairs),
        "birds": len(g),
        **{
            k: paired_stats([np.mean([r[k] for r in z]) for z in g.values()], False)
            for k in ("rank", "diff")
        },
    }


def compare(train, v, details=False, block=False):
    w = weights(v)
    y = np.array([r["end"] for r in v])
    a = np.average([r["end"] for r in train], weights=weights(train))
    b = np.average(y, weights=w)
    scores = {}

    def base(y):
        return y * np.log2(a) + (1 - y) * np.log2(1 - a)

    scores["constant"] = base(y)
    out = {
        "train_n": len(train),
        "test_n": len(v),
        "train_rate": a,
        "test_rate": b,
        "train_groups": len(by(train, "bird")),
        "test_groups": len(by(v, "bird")),
        "constant_loss": -np.average(scores["constant"], weights=w),
    }
    for key in MODELS if details else ["time", "change"]:
        d, parameters = fit(train, v, key)
        p = np.exp(-np.logaddexp(0, -d))
        s = log2score(d, y)
        scores[key] = s
        out[key] = {
            "coefficients": parameters,
            "loss": -np.average(s, weights=w),
            "predicted": np.average(p, weights=w),
            "accuracy": np.average((p >= 0.5) == y, weights=w),
            "auc": roc_auc_score(y, d, sample_weight=w),
            "brier": np.average((y - p) ** 2, weights=w),
            "over_constant": gain(v, scores["constant"], s),
        }
        if key != "time":
            out[key]["over_time"] = gain(v, scores["time"], s)
        if details:
            out[key]["calibration"] = []
            for l in range(5):
                mask = (p >= l / 5) & (p < (l + 1) / 5)
                if mask.any():
                    out[key]["calibration"].append(
                        {
                            "bin": l,
                            "n": sum(mask),
                            "predicted": np.average(p[mask], weights=w[mask]),
                            "observed": np.average(y[mask], weights=w[mask]),
                        }
                    )
    if details:
        out["change_with_width"] = gain(v, scores["width"], scores["timing_width"])
        out["width_change_after_time"] = gain(v, scores["timing_width"], scores["both"])
        out["matched"] = {str(c): matches(v, block, c) for c in (25, 50, 100, 1000)}
    result = out["change"]
    out["passes"] = bool(
        result["coefficients"]["features"]["change"] > 0
        and out["test_groups"] >= 30
        and result["over_time"]["ci"][0] > 0
    )
    return out
