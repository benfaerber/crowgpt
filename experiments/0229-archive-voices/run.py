"""Evaluate the frozen rattle score without first detecting a pulse train."""

import json
import pickle
from collections import Counter

import numpy as np
from bank import HERE, OUT, SR, WIDTH, F, data, index, rattle
from sklearn.metrics import roc_auc_score

# isort: split
from distinct import graph, rows


def plain(x):
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    raise TypeError(type(x))


def write(path, x):
    path.write_text(json.dumps(x, default=plain, allow_nan=False, indent=2) + "\n")


def score():
    model = pickle.loads((rattle.OUT / "model.pkl").read_bytes())
    src = index()
    assert (
        len(src) == len({r["id"] for r in src}) == len({r["sha"] for r in src}) == 44934
    )
    out = {}
    drift = []
    with F.Run("0229 test archive search", ["verify and score"]).stage(
        "verify and score"
    ) as stage:
        for i, (r, v) in enumerate(zip(src, data(), strict=True), 1):
            ident = r["id"]
            assert ident == v["id"]
            x, t, db = (v[k] for k in ["x", "start", "energy"])
            assert len(t) > 0 and x.shape == (len(t), 1024) and db.shape == t.shape
            assert np.isfinite(x).all() and np.isfinite(db).all()
            assert t[0] == 0 and (np.diff(t[:-1]) == WIDTH).all()
            assert len(t) == 1 or 0 < t[-1] - t[-2] <= WIDTH
            err = abs(t[-1] / SR - max(0, r["duration"] - 3))
            drift.append(err)
            y = model.decision_function(x)
            assert np.isfinite(y).all()
            out[ident] = {"t": t / SR, "db": db, "y": y}
            if i % 1000 == 0 or i == len(src):
                stage.update(i, len(src))
    (OUT / "rattle.pkl").write_bytes(pickle.dumps(out, protocol=5))
    assert max(drift) < 0.01, sorted(drift)[-10:]
    return src, out, max(drift)


def peaks():
    return pickle.loads((OUT / "rattle.pkl").read_bytes())


def inspect(r, z):
    y = z["y"]
    t = z["t"]
    j = np.argmax(y)
    a, b = 0.002 * r["train"]["first"], 0.002 * r["train"]["last"]
    m = (a + b) / 2
    center = (t <= m) & (m < t + 3)
    assert center.any()
    return r | {
        "y": y[j],
        "target": max(y[center]),
        "hit": center[j],
        "full": t[j] <= a and b < t[j] + 3,
        "chance": center.mean(),
        "other": max(y[~center]) if not center.all() else None,
        "n": len(t),
    }


def numbers(g):
    h = [r for r in g if r["other"] is not None]
    return {
        "n": len(g),
        "contributors": len({r["who"] for r in g}),
        "positive": sum(r["y"] > 0 for r in g),
        "positive_on": sum(r["target"] > 0 for r in g),
        "centered_positive": sum(r["score"] > 0 for r in g),
        "peak_covers_center": sum(r["hit"] for r in g),
        "peak_covers_first_last": sum(r["full"] for r in g),
        "with_other_windows": len(h),
        "hits_with_alternative": sum(r["hit"] for r in h),
        "expected_hits_uniform": sum(r["chance"] for r in h),
        "median": np.median([r["y"] for r in g]),
    }


def search(a, z):
    out = {"files": len(a)}
    for value in [0, 2, 4, 6]:
        g = [r for r in a if max(z[r["id"]]["y"]) > value]
        out[str(value)] = {
            "files": len(g),
            "contributors": len({r["who"] for r in g}),
            "unseen": sum(not r["seen_person"] for r in g),
            "without_pulse_candidate": sum(not r["trains"] for r in g),
            "species": dict(Counter(r["species"] for r in g).most_common(10)),
        }
    return out


def main():
    src, z, drift = score()
    g = [inspect(r, z[r["id"]]) for r in rows()]
    reviewed = {r["id"] for r in g} | set.union(*graph())
    high = [r for r in g if r["kind"] == "candidate"]
    h = [r for r in high if r["grade"] in "RX"]
    fresh = [r for r in src if r["id"] not in reviewed]
    value = {
        "files": len(src),
        "windows": sum(len(p["y"]) for p in z.values()),
        "end_max_error": drift,
        "reviewed_excluded": len(reviewed),
        "short": sum(r["duration"] < 3 for r in src),
        "auc": {
            k: roc_auc_score([r["grade"] == "R" for r in h], [r[k] for r in h])
            for k in ["y", "target", "score", "duration"]
        },
        "by_grade": {k: numbers([r for r in high if r["grade"] == k]) for k in "RPX"},
        "fresh": search(fresh, z),
        "fresh_american": search(
            [r for r in fresh if r["species"] == "american-crow"], z
        ),
    }
    write(HERE / "results.json", value)
    print(json.dumps(value, default=plain))


if __name__ == "__main__":
    main()
