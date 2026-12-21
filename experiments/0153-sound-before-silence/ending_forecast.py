"""Forecast a local ending now or one caw ahead from the same acoustic prefix."""

import json
import pickle

import numpy as np
from measure import HERE, OUT
from models import blocks, holm, overview, predict, stats, tune


def trials(data, lead):
    for r in data:
        for k in range(3, min(6, r["n"] - lead) + 1):
            a = r["spans"][:k, 0]
            u, v = np.diff(a[-3:])
            change = v - u
            t = [
                k,
                k == 3,
                k == 4,
                k == 5,
                a[1] - a[0],
                np.mean(np.diff(a)),
                u,
                v,
                change,
                change / u,
                max(0, change),
                np.log(v),
                abs(change),
                a[-1] - a[0],
            ]
            yield r, k, np.array(t), r["n"] == k + lead


def analyze(data, lead, window):
    rows, k, t, y = zip(*trials(data, lead))
    group, who, rid, clean = [
        np.array([r[key] for r in rows]) for key in ["group", "who", "rid", "clean"]
    ]
    k = np.array(k)
    y = np.array(y)
    features = np.stack([r[window][i - 3 : i] for r, i in zip(rows, k)])
    design = blocks(np.array(t), features)
    train = group == "train"
    test = group == "test"
    assert not set(who[train]) & set(who[test])
    pred = {}
    penalties = {}
    for name, x in design.items():
        model, penalties[name] = tune(x[train], y[train], who[train])
        pred[name] = predict(model, x)
    out = {"train": int(train.sum()), "penalties": penalties}
    for tag, index in [
        ("test", test),
        ("clean", test & clean),
        ("recovered", group == "recovered"),
        ("video", group == "video"),
    ]:
        out[tag] = stats(
            who[index],
            rid[index],
            k[index],
            y[index],
            {key: p[index] for key, p in pred.items()},
            tag == "test",
        )
    cache = [
        dict(
            rid=r["rid"],
            who=r["who"],
            k=i,
            spans=r["spans"],
            clean=r["clean"],
            target=last,
            **{key: p[j] for key, p in pred.items()},
        )
        for j, (r, i, last) in enumerate(zip(rows, k, y))
        if test[j]
    ]
    (OUT / f"{window}-{lead}.pkl").write_bytes(pickle.dumps(cache))
    return out


def main():
    from scan import Run

    data = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] != "named"
    ]
    results = {}
    p = {}
    with Run("0153 endings beyond timing", ["forecast"]).stage("forecast") as stage:
        for window in ["early", "whole"]:
            for lead in [0, 1]:
                name = f"{window}-{lead}"
                results[name] = r = analyze(data, lead, window)
                overview(name, r["test"])
                p[name] = r["test"]["gain"]["sound_over_envelope"]["p"]
                stage.update(len(results), 4)
    results["holm"] = holm(p)
    print(results["holm"])
    (HERE / "results.json").write_text(
        json.dumps(results, allow_nan=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
