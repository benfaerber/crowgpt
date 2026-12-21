"""Frozen speaker direction in two-bird recordings, with solo controls."""

import json
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
from features import OUT, PAIR, corpus, describe, detect, load, power
from voices import model

NF = [1901, 1961, 14385, 14654, 14700, 14781, 15004, 15262, 15627, 15793, 15795]
HF = [
    1884,
    2122,
    2131,
    14181,
    14389,
    14390,
    14650,
    14651,
    14796,
    15131,
    15384,
    15692,
    15693,
    15736,
    15784,
    15797,
    15908,
]


def metric(y, groups):
    keys, idx = np.unique(groups, return_inverse=True)
    z = np.bincount(idx, weights=y) / np.bincount(idx)
    rng = np.random.default_rng(140)
    sims = (2 * rng.integers(0, 2, (50000, len(z))) - 1) @ (z - 0.5)
    lo, hi = np.percentile(rng.choice(z, (5000, len(z))).mean(1), [2.5, 97.5])
    return {
        "correct": float(sum(y)),
        "n": len(y),
        "dates": len(keys),
        "date_mean": z.mean(),
        "lo": lo,
        "hi": hi,
        "p": (1 + int(np.sum(abs(sims) >= abs(sum(z - 0.5)) - 1e-9))) / 50001,
    }


def measure(r, cut=16):
    p = power(load(r))
    env, spans = detect(p, cut)
    if len(spans) < 2:
        return None
    x = describe(p, env, spans)
    return dict(**r, **x, level=[env[a:b].max() for a, b in spans])


def edges(x, one=False):
    k = 1 if one else max(1, len(x) // 3)
    return np.median(x[:k], axis=0), np.median(x[-k:], axis=0)


def score(train, test, one=False):
    m = model().fit([r["voice"] for r in train], [r["bird"] == PAIR[1] for r in train])
    v = m.decision_function(
        np.array([edges(r["patches"], one) for r in test]).reshape(2 * len(test), -1)
    ).reshape(len(test), 2)
    return v


def main():
    allrows = {r["id"]: r for r in corpus()}
    assert all(all(name in allrows[i]["text"] for name in PAIR) for i in NF + HF)
    dates = {allrows[i]["date"] for i in NF + HF}
    pair = [
        r for r in pickle.load((OUT / "features.pkl").open("rb")) if r["bird"] in PAIR
    ]
    train = [r for r in pair if r["date"] not in dates]
    control = [r for r in pair if r["date"] in dates and len(r["patches"]) >= 2]
    res = {"listed": len(NF + HF), "train": len(train), "dates": len(dates)}
    for cut in (16, 20, 12):
        test = [r for i in NF + HF if (r := measure(allrows[i], cut)) is not None]
        y = np.array([r["id"] in HF for r in test])
        day = np.array([r["date"] for r in test])
        sign = y * 2 - 1
        v = score(train, test)
        vo = score(train, test, True)
        lv = np.array([edges(r["level"]) for r in test])

        def check(x, sign=sign, day=day):
            z = 0.5 + 0.5 * np.sign((x[:, 0] - x[:, 1]) * sign)
            return dict(
                **metric(z, day),
                by_first={
                    k: [float(z[sign == a].sum()), int(sum(sign == a))]
                    for k, a in zip(PAIR, (-1, 1))
                },
            )

        res[str(cut)] = {
            "direction": check(v),
            "outermost": check(vo),
            "level": check(lv),
            "first_accuracy": float(((v[:, 0] > 0) == y).mean()),
            "last_accuracy": float(((v[:, 1] > 0) != y).mean()),
            "predicted_change": float(np.mean((v[:, 0] > 0) != (v[:, 1] > 0))),
            "both_correct": int(np.sum(((v[:, 0] > 0) == y) & ((v[:, 1] > 0) != y))),
        }
    if control:
        v = score(train, control)
        res["solo"] = {
            "n": len(control),
            "predicted_change": float(np.mean((v[:, 0] > 0) != (v[:, 1] > 0))),
            "accuracy": float(
                np.mean(
                    (v > 0)
                    == np.array([r["bird"] == PAIR[1] for r in control])[:, None]
                )
            ),
        }
    print(res["16"], res.get("solo"))
    (HERE / "results.json").write_text(json.dumps(res, indent=2) + "\n")


if __name__ == "__main__":
    main()
