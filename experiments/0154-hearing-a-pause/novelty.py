"""Is the latest pulse unusual or is the whole triplet variable?"""

import json
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0153-sound-before-silence"))
from envelopes import measured, pairs, windows
from measure import LEVEL, OUT, PULSE
from models import aggregate, loss, predict, summary, train_model, weights


def distance(z, scale):
    shape = z[:, :, 2 : len(LEVEL)].astype(float)
    return (abs(shape - shape.mean(1, keepdims=True)) * 1.5 / scale).mean(2)


def stats(y, who, rid, x, idx, d, edges):
    rates, count = pairs(rid, who, x, y, idx)
    v = d[:, -1]
    earlier = d[:, :2].mean(1)
    avg = d.mean(1)
    out = {"n": int(idx.sum()), "matched": count}
    w = weights(who[idx])
    bins = np.digitize(v[idx], edges)
    out["rates"] = [
        np.average(y[idx][bins == i], weights=w[bins == i])
        if np.any(bins == i)
        else None
        for i in range(4)
    ]
    for name, m in [
        ("latest", v),
        ("earlier", earlier),
        ("mean", avg),
        ("excess", v - earlier),
    ]:
        out[name] = measured(rates, m)
    return out


def main():
    data = pickle.loads((PULSE / "features.pkl").read_bytes())
    g, rid, who, t, x, labels, z, _ = map(np.asarray, zip(*data))
    train = g == "train"
    test = g == "test"
    strong = windows(g, rid, t, x)
    scale = z[train, :, 2 : len(LEVEL)].astype(float).std((0, 1))
    d = distance(z, scale)
    y = labels[:, 0]
    edges = np.quantile(d[train, -1], [0.25, 0.5, 0.75])
    out = {"scale": scale.tolist(), "quartiles": edges.tolist()}
    time = np.column_stack(
        [x, x[:, 0] == 3, x[:, 0] == 4, x[:, 0] == 5, np.log(x[:, 8])]
    )
    pred = {}
    for name, a in [
        ("time", time),
        ("latest", np.column_stack([time, d[:, -1]])),
        ("mean", np.column_stack([time, d.mean(1)])),
        ("both", np.column_stack([time, d.mean(1), d[:, -1]])),
    ]:
        model = train_model(a[train], y[train], weights(who[train]), 0.03)
        pred[name] = predict(model, a)
    subsets = [
        ("train", train, 0),
        ("test", test, 0),
        ("strong", test & strong, 0),
        ("long", test, 1),
        ("loose", test, 3),
        ("recovered", g == "recovered", 0),
        ("video", g == "video", 0),
    ]
    for tag, idx, j in subsets:
        target = labels[:, j]
        out[tag] = stats(target, who, rid, x, idx, d, edges)
        out[tag]["gain"] = {
            a + "_over_" + b: summary(
                aggregate(
                    who[idx],
                    loss(target[idx], pred[b][idx]) - loss(target[idx], pred[a][idx]),
                )
            )
            for a, b in [("latest", "time"), ("mean", "time"), ("both", "mean")]
        }
    strict = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] == "test"
    ]
    tick = []
    truth = []
    who = []
    rid = []
    clean = []
    env = []
    for r in strict:
        for k in range(3, min(6, r["n"]) + 1):
            u, v = np.diff(r["spans"][k - 3 : k, 0])
            tick.append([k, u, 0, 0, 0, 0, 0, 0, v])
            env.append(r["early"][k - 3 : k])
            truth.append(k == r["n"])
            who.append(r["who"])
            rid.append(r["rid"])
            clean.append(r["clean"])
    fixed = distance(np.stack(env), scale)
    for tag, idx in [
        ("isolated", np.ones(len(tick), bool)),
        ("clean", np.array(clean)),
    ]:
        out[tag] = stats(
            np.array(truth),
            np.array(who),
            np.array(rid),
            np.array(tick),
            idx,
            fixed,
            edges,
        )
    (HERE / "novelty.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
    for key in list(out)[2:]:
        r = out[key]
        print(
            key,
            np.round(r["rates"], 3),
            [r[x]["mean"] for x in ["latest", "earlier", "mean", "excess"]],
            {k: v["mean"] for k, v in r.get("gain", {}).items()},
        )


if __name__ == "__main__":
    main()
