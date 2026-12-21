"""Replication on 0147 plus end-detection waits and early entry timing."""

import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0150-when-does-the-partner-enter"))
from display import F
from timing import marked


def summary(test, values):
    keys, index = np.unique([r["who"] for r in test], return_inverse=True)
    groups = np.bincount(index, weights=values) / np.bincount(index)
    rng = np.random.default_rng(152)
    means = rng.choice(groups, (3000, len(keys))).mean(1)
    return [float(groups.mean()), *np.quantile(means, [0.025, 0.975]).tolist()]


def times(rows, k):
    return (
        np.array(
            [
                [y[k - 1] - y[k - 2], y[k] - y[k - 1]]
                for y in (r["spans"][:, 0] for r in rows)
            ]
        ).T
        * 10
    )


def check(data, k):
    train = [r for r in data if r["group"] == "train" and r["n"] > k]
    test = [r for r in data if r["group"] == "test" and r["n"] > k]
    stops = [r for r in data if r["group"] == "test" and r["n"] == k]
    prev, actual = times(train, k)
    base = np.median(actual)
    stop0 = np.quantile(actual, 0.95, method="higher")
    slack = np.quantile(actual - prev, 0.95, method="higher")
    last, obs = times(test, k)
    err = abs(last - obs)
    ref = abs(base - obs)
    waits = np.array(
        [10 * (r["spans"][k - 1, 0] - r["spans"][k - 2, 0]) + slack for r in stops]
    )
    return {
        "k": k,
        "continuing": len(test),
        "recordists": len({r["who"] for r in test}),
        "baseline_interval_ms": float(base),
        "mae": summary(test, err),
        "ref": summary(test, ref),
        "improvement": summary(test, ref - err),
        "within": summary(test, err <= 100),
        "ref_within": summary(test, ref <= 100),
        "stop_n": len(stops),
        "fixed_wait": float(stop0),
        "added_wait": float(slack),
        "adaptive_wait": summary(stops, waits),
        "wait_saved": summary(stops, stop0 - waits),
        "false_stop_ref": summary(test, obs > stop0),
        "false_stop_adaptive": summary(test, obs > last + slack),
    }


def main():
    data = pickle.loads(
        (
            F.DATA / "experiments/0147-how-early-is-count-predictable/sequences.pkl"
        ).read_bytes()
    )
    out = {k: check(data, k) for k in [2, 3, 4]}
    clear = [
        r for r in marked() if r["match"] and r["quality"] == "clear" and r["n"] >= 3
    ]

    def when(r):
        a = r["a"]
        diff = r["b"] - (2 * a[-1] - a[-2])
        return "early" if diff < -10 else "late" if diff > 10 else "near"

    out["entry"] = {
        k: Counter(when(r) for r in clear if r["timing"] == k)
        for k in ["before", "during", "after"]
    }
    print([(r["name"], r["gap"], when(r)) for r in clear if when(r) != "late"])
    (HERE / "check.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
