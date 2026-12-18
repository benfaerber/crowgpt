"""Grouped prediction of measured elements and, separately, responses to manipulated stimuli."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alarm_table as at  # isort: skip
from collections import Counter
from itertools import combinations

import numpy as np
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression

CODES = {
    "bandwidth": "H",
    "irregularity": "J",
    "entropy": "O",
    "power": "P",
    "duration": "L",
    "modulation": "K",
    "slope": "I",
    "peak": "E",
}


def decisions(y, p):
    y = np.asarray(y, bool)
    p = np.asarray(p, float)
    assert len(y) == len(p) and len(p) > 0 and np.isfinite(p).all() and np.all((p >= 0) & (p <= 1))
    z = p >= 0.5
    out = {
        "n": len(y),
        "positive": int(y.sum()),
        "tp": int((y & z).sum()),
        "fp": int((~y & z).sum()),
        "accuracy": float(np.mean(z == y)),
        "brier": float(np.mean((p - y) ** 2)),
        "mean_prediction": float(np.mean(p)),
    }
    if y.any() and (~y).any():
        out["balanced"] = float((z[y].mean() + (~z[~y]).mean()) / 2)
        diff = p[y, None] - p[None, ~y]
        out["rank"] = float(((diff > 1.0e-10) + 0.5 * (np.abs(diff) <= 1.0e-10)).mean())
    return out


def fit(x, y, w, t):
    model = LogisticRegression(C=1, solver="lbfgs", max_iter=500, tol=1e-9)
    model.fit(x, y, sample_weight=w * len(x) / w.sum())
    assert model.n_iter_[0] < 500
    return model.predict_proba(t)[:, 1]


def elements(train, target, keys):
    def labels(block):
        return np.array([q["B"] for q in block]), np.array([q["C"].endswith("aerial") for q in block])

    def signals(block):
        return np.array([[float(r[k]) for k in keys] for r in block])

    g, y = labels(train)
    h, z = labels(target)
    x = signals(train)
    xt = signals(target)
    p = np.full(len(target), np.nan)
    for held in np.unique(h):
        obs = g != held
        use = h == held
        assert not set(h[use]) & set(g[obs])
        counts = Counter(zip(g[obs], y[obs], strict=True))
        size = Counter(q[1] for q in counts)
        w = np.array([1 / (counts[b, v] * size[v]) for b, v in zip(g[obs], y[obs], strict=True)])
        assert abs(w.sum() - 2) < 1e-8
        a = x[obs]
        mu = np.average(a, axis=0, weights=w)
        sd = np.sqrt(np.average((a - mu) ** 2, axis=0, weights=w))
        p[use] = fit((a - mu) / sd, y[obs], w, (xt[use] - mu) / sd)
    scores = {(b, v): p[(h == b) & (z == v)].mean() for b, v in sorted(set(zip(h, z, strict=True)))}
    diff = np.array([scores[b, True] - scores[b, False] for b in sorted(set(h[z]) & set(h[~z]))])
    return {
        "element": decisions(z, p),
        "territory": decisions([k[1] for k in scores], list(scores.values())),
        "pairs": {
            "n": len(diff),
            "wins": int((diff > 1e-10).sum()),
            "ties": int((abs(diff) <= 1e-10).sum()),
        },
    }


def acoustic(tables, st):
    names = list(CODES)[:4]
    runs = {"four": "HJOP", "slope_and_peak": "IE", **CODES}
    runs.update({"_".join(x): "".join(CODES[k] for k in x) for x in combinations(names, 2)})
    out = {}
    for i, key in enumerate(("core", "full", "fixed_width")):
        data = tables[key]
        configs = runs if key != "fixed_width" else {"four": runs["four"]}
        out[key] = {k: elements(data, data, v) for k, v in configs.items()}
        st.update(i + 1, 5)
    for i, key in enumerate(("synthetic", "remeasured")):
        out[key] = {
            training: {
                k: elements(tables[training], tables[key], v)
                for k, v in runs.items()
                if not set("OP") & set(v)
            }
            for training in ("core", "full")
        }
        st.update(4 + i, 5)
    return out


FLAGS = {
    "four": [0, 1, 2, 3],
    "changes": [1, 2, 3],
    "base_hook": [0, 1],
    **{k: [i] for i, k in enumerate(at.FLAGS)},
}


def predict(rows, method):
    """Never reuse a response from the held territory or focal bird."""
    cases = [q for q in rows if q["D"] in at.SYNTH]
    g = np.array([q["area"] for q in cases])
    bird = np.array([q["C"] for q in cases])
    ty = np.array([q["D"] for q in cases])
    y = np.array([q["y"] for q in cases], bool)
    x = np.array([q["x"] for q in cases], float)
    hold = np.isin(ty, at.HYBRID)
    assert len(y) == 192 and hold.sum() == 96
    pred = {k: [] for k in (*FLAGS, "majority", "prevalence")}
    for i in np.flatnonzero(hold):
        use = g != g[i]
        if method != "same_treatment":
            use &= ty != ty[i]
        assert not (bird[use] == bird[i]).any()
        if method != "same_treatment":
            assert ty[i] not in set(ty[use])
        w = np.ones(use.sum())
        if method == "equal":
            counts = Counter(ty[use])
            w = np.array([1 / counts[k] for k in ty[use]])
        for name, idx in FLAGS.items():
            p = fit(x[use][:, idx], y[use], w, x[i : i + 1, idx])
            pred[name].append(float(p[0]))
        pred["majority"].append(int(x[i, 1:].sum() >= 2))
        pred["prevalence"].append(float(np.average(y[use], weights=w)))
    out = {}
    for k, p in pred.items():
        truth = y[hold]
        by = {}
        for c in at.HYBRID:
            mask = ty[hold] == c
            by[c] = decisions(truth[mask], np.array(p)[mask])
        out[k] = {"overall": decisions(truth, p), "types": by}
    return out


def playback(rows, st):
    rates = {}
    for n in "1234":
        v = [q for q in rows if q["A"] == n]
        rates[n] = {
            k: dict(Counter(q["F"] for q in v if q["D"] == k)) for k in sorted({q["D"] for q in v})
        }
    matches = []
    for q in rows:
        if q["D"] != at.CHANGED:
            continue
        (t,) = [v for v in rows if v["D"] == at.AERIAL and v["A"] == q["A"] and v["area"] == q["area"]]
        assert t["C"] == q["C"] and t["x"][1:] == q["x"][1:]
        matches.append([int(t["G"]), int(q["G"]), t["y"], q["y"]])
    assert len(matches) == 16
    first, other, a, b = np.array(matches).T
    w = int((a > b).sum())
    l = int((b > a).sum())
    assert np.all(first != other)
    check = {
        "aerial_wins": w,
        "aerial_losses": l,
        "ties": len(a) - w - l,
        "reference": float(binomtest(w, w + l, 0.5, alternative="greater").pvalue) if w + l else 1.0,
        "aerial_first": int((first < other).sum()),
        "wins_when_first": int(((first < other) & (a > b)).sum()),
        "matched_accuracy_limit": 1 - (w + l) / (2 * len(a)),
        "observations": matches,
    }
    out = {"matched": check, "rates": rates}
    for j, method in enumerate(("unseen", "equal", "same_treatment")):
        out[method] = predict(rows, method)
        st.update(j + 1, 3)
    brier = lambda k: out["unseen"][k]["overall"]["brier"]
    out["passes"] = all(brier("four") < brier(k) for k in ("changes", "prevalence", "base"))
    return out


def controlled(rows):
    """Follow-up. The three interventions in the same 16 listeners, relative to one shared hybrid."""
    by = {}
    for q in rows:
        if q["A"] != "4":
            continue
        by.setdefault(q["C"], {})[q["D"]] = (q["y"], q["x"], int(q["G"]))
    assert len(by) == 16
    out = {}
    for flag, key in [(0, at.AERIAL), (2, "no hook at aerial PF"), (3, "flat no hook")]:
        changes = []
        for t in by.values():
            y, x, a = t[key]
            z, h, b = t[at.CHANGED]
            assert np.flatnonzero(np.array(x) != np.array(h)).tolist() == [flag]
            changes.append([int(b < a), z, y])
        f, z, y = np.array(changes).T
        up = int((y > z).sum())
        down = int((y < z).sum())
        out[at.FLAGS[flag]] = {
            "increases": up,
            "decreases": down,
            "ties": len(y) - up - down,
            "hybrid_first": int(f.sum()),
            "observations": changes,
        }
    a = np.array(out["base"]["observations"])
    total = int(a[:, 1:].sum())
    out["three_flag_limit"] = max(total, 32 - total) / 32
    return out
