"""Leave one date out for the two observer-identified birds."""

import json
import pickle
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / d)
    for d in ["0153-sound-before-silence", "0150-when-does-the-partner-enter"]
]
from display import ROWS
from measure import OUT, describe, features
from models import blocks, loss, predict, train_model
from timing import marked


def exchanges():
    necklace = {"02", "07", "08", "19", "22", "61"}
    for r in marked():
        if not (
            r["match"]
            and r["quality"] == "clear"
            and r["group"] == "pair"
            and r["n"] >= 2
        ):
            continue
        y = features.load(ROWS[r["rid"]])
        yield {
            "rid": r["rid"],
            "name": r["name"],
            "date": r["date"],
            "who": "Necklace" if r["name"] in necklace else "Half Dome",
            "spans": np.array([(a, a + 12) for a in r["a"]]),
            "n": r["n"],
            "reply": r["b"],
            "early": np.stack([describe(y[a * 160 : (a + 12) * 160]) for a in r["a"]]),
        }


def inputs(data, lead, window):
    for r in data:
        for k in range(2, min(4 - lead, r["n"] - lead) + 1):
            a = r["spans"][:k, 0]
            if "reply" in r and a[-1] + 12 >= r["reply"]:
                continue
            u, v = a[1] - a[0], a[-1] - a[-2]
            time = [r["who"] == "Necklace", k == 3, k == 4, u, v, v - u, abs(v - u)]
            yield r, k, time, r[window][k - 2 : k], r["n"] == k + lead


def interval(dates, x):
    days, index = np.unique(dates, return_inverse=True)
    rng = np.random.default_rng(155)
    w = rng.multinomial(len(days), np.full(len(days), 1 / len(days)), size=5000)
    vals = w @ np.bincount(index, weights=x) / (w @ np.bincount(index))
    return [np.mean(x), *np.quantile(vals, [0.025, 0.975]).tolist()]


def score(dates, y, p):
    losses = {k: loss(y, v) for k, v in p.items()}
    out = {
        "n": len(y),
        "ending": int(y.sum()),
        "dates": len(set(dates)),
        "auc": {k: roc_auc_score(y, v) for k, v in p.items()},
        "correct": {k: int(((v >= 0.5) == y).sum()) for k, v in p.items()},
    }
    for a, b in [
        ("time", "envelope"),
        ("time", "sound"),
        ("envelope", "sound"),
        ("past", "sound"),
        ("envelope", "relative"),
    ]:
        out[b + "_over_" + a] = interval(dates, losses[a] - losses[b])
    return out


def analyze(data, window, lead, brief=False):
    rows, k, time, z, y = zip(*inputs(data, lead, window))
    y = np.array(y)
    exchange = np.array(["reply" in r for r in rows])
    bird = np.array([r["who"] for r in rows])
    dates = np.array([r["date"] for r in rows])
    x = blocks(np.array(time), np.array(z))
    pred = {key: np.zeros(len(rows)) for key in x}
    for day in sorted(set(dates)):
        test = dates == day
        train = ~exchange & ~test
        for key, arr in x.items():
            m = train_model(arr[train], y[train], np.ones(sum(train)), 0.03)
            pred[key][test] = predict(m, arr[test])

    def evaluate(mask):
        return score(dates[mask], y[mask], {key: p[mask] for key, p in pred.items()})

    out = {"solo": evaluate(~exchange)}
    if brief:
        return out["solo"]
    for name in features.PAIR:
        out[name] = evaluate(~exchange & (bird == name))
    if any(exchange):
        out["transfer"] = evaluate(exchange)
        out["clip12"] = {
            n: {key: float(p[i]) for key, p in pred.items()}
            for i, (r, n) in enumerate(zip(rows, k))
            if r.get("name") == "12"
        }
    cache = [
        dict(
            rid=r["rid"],
            k=j,
            exchange=bool(exchange[i]),
            y=bool(y[i]),
            **{key: float(p[i]) for key, p in pred.items()},
        )
        for i, (r, j) in enumerate(zip(rows, k))
    ]
    (OUT.parent / HERE.name / f"{window}-{lead}.json").write_text(json.dumps(cache))
    return out


def main():
    from scan import Run

    (OUT.parent / HERE.name).mkdir(exist_ok=True)
    solo = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] == "named"
    ]
    short = [r for r in solo if np.diff(r["spans"][:, 0]).max() <= 150]
    paired = list(exchanges())
    out = {}
    with Run("0155 familiar voices", ["dates"]).stage("dates") as stage:
        for window in ["early", "whole"]:
            for lead in [0, 1]:
                r = analyze(solo + (paired if window == "early" else []), window, lead)
                r["short_gaps"] = analyze(short, window, lead, True)
                out[f"{window}-{lead}"] = r
                print(window, lead, r["solo"], flush=True)
                stage.update(len(out), 4)
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
