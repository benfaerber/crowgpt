"""How useful is the previous count alongside the current opening tempo?"""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0165-rhythm-forecast"))
from model import assess, groups, load, weights


def rows(files):
    for f in files:
        for x, y in zip(f["series"], f["series"][1:]):
            yield {
                "who": f["who"],
                "rid": f["rid"],
                "prev": min(x["n"], 6) - 2,
                "count": min(y["n"], 6) - 2,
                "tempo": (y["a"][1] - y["a"][0]) / 20,
            }


def run():

    data = dict(groups(load()))
    tr = list(rows(data["train"]))
    te = list(rows(data["test"]))
    assert not {r["who"] for r in tr} & {r["who"] for r in te}
    train = len(tr)
    y = np.array([r["count"] for r in tr + te])
    prev = np.array([r["prev"] for r in tr + te])
    tempo = np.array([r["tempo"] for r in tr + te])[:, None]
    w = weights(tr)
    mode = max(range(5), key=lambda v: w @ (y[:train] == v))
    res = {"training_mode": mode + 2, "training_pairs": train}
    pred = {}
    for name, x in [
        ("base", np.ones_like(tempo)),
        ("prior", np.eye(5)[prev]),
        ("pace", tempo),
        ("both", np.column_stack([tempo, np.eye(5)[prev]])),
    ]:
        model = LogisticRegression(C=1, max_iter=1000).fit(
            x[:train], y[:train], sample_weight=w
        )
        p = model.predict_proba(x[train:])
        pred[name] = -np.log2(p[np.arange(len(te)), y[train:]])
        ref = "pace" if name == "both" else "base"
        res[name] = assess(
            te,
            np.column_stack(
                [p.argmax(1) == y[train:], pred[name], pred[ref] - pred[name]]
            ),
        )
    exact = np.array(
        [
            x["n"] == y["n"]
            for f in data["test"]
            for x, y in zip(f["series"], f["series"][1:])
        ]
    )
    res["repeat"] = assess(te, np.column_stack([exact, prev[train:] == y[train:]]))
    (HERE / "forecast.json").write_text(json.dumps(res, indent=2) + "\n")
    print(
        mode + 2,
        len(te),
        [
            (k, np.round(r["means"], 3), np.round(r["delta"], 3))
            for k, r in res.items()
            if isinstance(r, dict)
        ],
    )


if __name__ == "__main__":
    run()
