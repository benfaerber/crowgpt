"""Pairwise performance on the exact same recordings."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0187-quiet-partner"))
from detect import ROWS, dataset, extract, save, score

spec = importlib.util.spec_from_file_location(
    "baseline140", HERE.parent / "0140-who-answered/run.py"
)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


def common(a, b, meta):
    names = sorted(set(a) & set(b))
    keys, idx = np.unique([meta[k]["date"] for k in names], return_inverse=True)
    rng = np.random.default_rng(195)
    w = rng.exponential(size=(5000, len(keys)))
    out = {"n": len(names), "dates": len(keys)}

    def results(p):
        x = np.array([p[k] for k in names])
        y = np.array([meta[k]["female"] for k in names])
        assert np.all(x[:, 0] != x[:, 1])
        return [
            ((x[:, 0] > x[:, 1]) == y),
            (((x[:, 0] > 0) == y) & ((x[:, 1] > 0) != y)),
        ]

    for label, start, end in zip(["order", "both"], results(a), results(b)):
        diff = end.astype(float) - start
        day = np.bincount(idx, weights=diff) / np.bincount(idx)
        flips = np.array([0.0])
        for v in day[day != 0]:
            flips = np.r_[flips + v, flips - v]
        out[label] = {
            "old": int(start.sum()),
            "new": int(end.sum()),
            "fixed": int(sum(diff > 0)),
            "lost": int(sum(diff < 0)),
            "average": [day.mean(), *np.quantile(w @ day / w.sum(1), [0.025, 0.975])],
            "sign_p": float(np.mean(abs(flips) >= abs(day.sum()) - 1e-9)),
        }
    return out


def baseline(labels, train):
    old_rows = [
        (r["name"], v) for r in labels if (v := old.measure(ROWS[r["rid"]])) is not None
    ]
    base = dict(
        zip([k for k, v in old_rows], -old.score(train, [v for k, v in old_rows]))
    )
    return base


def main():
    labels, clear, train, general, controls, feat = dataset()
    docs = {r["name"]: r for r in labels}
    raw = extract(labels, clear, controls, train, feat)
    general_raw = extract(labels, clear, controls, general, feat)
    base = baseline(labels, train)
    base.update(
        dict(zip([str(r["id"]) for r in controls], -old.score(train, controls)))
    )
    predictions = {
        "old": base,
        "intermediate": score(train, raw, "old_third", feat),
        "current": score(train, raw, "gate", feat),
        "other_voice": score(general, raw, "gate", feat),
        "other_all": score(general, general_raw, "gate", feat),
    }
    out = {}
    for k, v in predictions.items():
        solos = [s for name, s in v.items() if name not in docs]
        out[k] = {
            "solos": len(solos),
            "false": sum(int((s[0] > 0) != (s[1] > 0)) for s in solos),
        }
        predictions[k] = {name: s for name, s in v.items() if name in docs}
        q = common(predictions[k], predictions[k], docs)
        out[k].update(n=q["n"], ranked=q["order"]["new"], both=q["both"]["new"])
        print(k, out[k])
    for k in ["old", "intermediate", "other_voice", "other_all"]:
        out[k + "_to_current"] = common(predictions[k], predictions["current"], docs)
        print(k, out[k + "_to_current"])
    assert out["old"]["ranked"] == 16 and out["current"]["ranked"] == 24
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
