"""Use vigilance before a second call, without estimating a bird-specific baseline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seet_trials as st  # isort: skip
from itertools import combinations

import numpy as np
from sklearn.linear_model import LogisticRegression


def compare(pairs):
    out = {}
    units = [a.territory for a, b in pairs]
    for k, direction in (("scan", 1), ("reaction", -1), ("flee", -1), ("cover", -1)):
        m = np.array([[getattr(a, k), getattr(b, k)] for a, b in pairs], float)
        if len(m):
            z = st.signed(direction * (m[:, 1] - m[:, 0]), units)
            z["means"] = m.mean(0).tolist()
            z["difference"] = float(np.mean(m[:, 1] - m[:, 0]))
            out[k] = z
        else:
            out[k] = {"n": 0}
    return out


def pair_tests(x, source):
    old = {a.bird for a, b in source}
    territories = {a.territory for a, b in source}
    tests = {
        "all": x,
        "young": [t for t in x if t[0].young],
        "no_young": [t for t in x if not t[0].young],
        "first": [(a, b) for a, b in x if b.order == 1],
        "second": [(a, b) for a, b in x if b.order == 2],
        "new_bird": [t for t in x if t[0].bird not in old],
        "new_place": [t for t in x if t[0].territory not in territories],
        "clean_dates": [
            (a, b)
            for a, b in x
            if a.date_ok and b.date_ok and (a.day - b.day).days * (a.order - b.order) >= 0
        ],
        "same_day": [(a, b) for a, b in x if a.day == b.day],
    }
    return {k: compare(z) for k, z in tests.items()}


def classify(x, y, v):
    avg = x.mean(0)
    sd = np.maximum(x.std(0), 1e-10)
    model = LogisticRegression(C=1, tol=1.0e-9, max_iter=400).fit((x - avg) / sd, y)
    return model.predict_proba((v - avg) / sd)[:, 1]


def cutoff(x, y):
    cuts = np.unique(x)
    return cuts[((x[:, None] >= cuts) == y[:, None]).sum(0).argmax()]


def transfer(pairs, other, leave=True):
    a = [v for row in pairs for v in row]
    b = [v for row in other for v in row]

    def raw(z):
        return (
            np.array([[x.scan, -x.reaction] for x in z]),
            np.array([x.seet for x in z], bool),
            np.array([x.territory for x in z]),
        )

    x, y, g = raw(a)
    w, v, h = raw(b)
    predicted = np.zeros((len(v), 3), bool)
    cuts = []
    for t in np.unique(h):
        train = g != t if leave else np.ones(len(g), bool)
        test = h == t
        if leave:
            assert not set(g[train]) & set(h[test])
        thresholds = np.array([cutoff(x[train, k], y[train]) for k in range(2)])
        cuts.append(thresholds)
        predicted[test, :2] = w[test] >= thresholds
        predicted[test, 2] = classify(x[train], y[train], w[test]) >= 0.5
    result = {}
    for j, key in enumerate(["scan", "response", "combined"]):
        correct = predicted[:, j] == v
        result[key] = {
            "n": len(v),
            "right": int(correct.sum()),
            "seet": int(correct[v].sum()),
            "control": int(correct[~v].sum()),
            "equal_territory": float(np.mean([correct[h == t].mean() for t in np.unique(h)])),
        }
        if j < 2:
            vals = np.array(cuts)[:, j]
            result[key]["cut"] = [float(vals.min()), float(vals.max())]
    return result


def compare_pairs(x, y, mask=None):
    """For two listeners, does the larger x also have the larger y? Split ties in either measure."""
    t = []
    for i, j in combinations(range(len(x)), 2):
        if mask is not None and mask[i] != mask[j]:
            continue
        t.append((x[i] - x[j]) * (y[i] - y[j]))
    a = np.asarray(t)
    return {
        "n": len(t),
        "wins": int((a > 1e-10).sum()),
        "ties": int((abs(a) <= 1.0e-10).sum()),
        "score": float(((a > 1e-10) + 0.5 * (abs(a) <= 1e-10)).mean()) if len(t) else None,
    }


def same_birds(a, b):
    by = {v.bird: (v, w) for v, w in b}
    cases = [(v, w, *by[v.bird]) for v, w in a if v.bird in by]
    assert len(cases) == 21
    z = {}
    for key in ("scan", "flee", "cover", "reaction"):
        direction = 1 if key == "scan" else -1
        m = np.array([[getattr(t, key) for t in c] for c in cases])
        diff = direction * (m[:, 1::2] - m[:, ::2])
        z[key] = {
            "means": m.mean(0).tolist(),
            "changes": diff.mean(0).tolist(),
            "more_in_urgent": st.signed(diff[:, 0] - diff[:, 1], [t[0].territory for t in cases]),
            "association": compare_pairs(diff[:, 0], diff[:, 1]),
        }
    return z


def relative(pairs):
    by_arm = {}
    for j, name in enumerate(("control", "seet")):
        rows = [r[j] for r in pairs]
        differences = [u.scan - v.scan for u in rows for v in rows if not u.flee and v.flee]
        by_arm[name] = {
            "pairs": len(differences),
            "rank": float(np.mean([0.5 + 0.5 * np.sign(x) for x in differences]))
            if differences
            else None,
        }
    scan = [b.scan - a.scan for a, b in pairs]
    order = [b.order for a, b in pairs]
    for key in ("flee", "reaction", "cover"):
        drop = [getattr(a, key) - getattr(b, key) for a, b in pairs]
        by_arm[key] = {"all": compare_pairs(scan, drop), "same_order": compare_pairs(scan, drop, order)}
    return by_arm


def forecast(pairs):
    rows = [x for t in pairs for x in t]
    g = np.array([x.territory for x in rows])
    exp = np.array([x.exp for x in rows])
    z = np.array([[x.exp == 2, x.order == 2, x.seet, x.scan] for x in rows], float)
    target = np.array([x.flee for x in rows])
    out = {}
    for k, idx in (
        ("context", [0, 1, 2]),
        ("with_scan", [0, 1, 2, 3]),
        ("no_prefix", [0, 1]),
        ("scan_only", [0, 1, 3]),
    ):
        x = z[:, idx]
        p = np.full(len(g), np.nan)
        for t in np.unique(g):
            mask = g == t
            p[mask] = classify(x[~mask], target[~mask], x[mask])
        assert np.isfinite(p).all()
        loss = (p - target) ** 2
        out[k] = {
            "mean": float(loss.mean()),
            "equal_territory": float(np.mean([loss[g == t].mean() for t in np.unique(g)])),
            "by_study": [float(loss[exp == u].mean()) for u in (2, 3)],
        }
    return out


def run():
    data, audit = st.read()
    out = {"audit": audit}
    names = {t: i for i, t in enumerate(sorted({a.territory for x in data.values() for a, b in x}))}
    birds = {t: i for i, t in enumerate(sorted({a.bird for x in data.values() for a, b in x}))}
    for k, other in [(2, 3), (3, 2)]:
        x = data[k]
        out[str(k)] = {
            "pairs": pair_tests(x, data[other]),
            "leave_area": transfer(data[other], x),
            "simple": transfer(data[other], x, False),
            "associations": relative(x),
            "paired_values": [
                [
                    names[a.territory],
                    birds[a.bird],
                    b.order,
                    a.young,
                    a.scan,
                    b.scan,
                    a.reaction,
                    b.reaction,
                ]
                for a, b in x
            ],
        }
    out["shared"] = same_birds(data[2], data[3])
    out["forecast"] = forecast(data[2] + data[3])
    out["passes"] = (
        all(out[k]["pairs"]["all"]["scan"]["equal_unit"] >= 0.70 for k in "23")
        and out["3"]["pairs"]["new_bird"]["scan"]["equal_unit"] >= 0.65
    )
    return out
