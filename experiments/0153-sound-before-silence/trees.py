"""Check if the nonlinear gain comes from the newest voice measurements."""

import json
import pickle

import numpy as np
from ending_forecast import trials
from measure import HERE, OUT, PULSE
from models import aggregate, blocks, loss, summary, weights
from scan import Run
from sklearn.ensemble import HistGradientBoostingClassifier


def comparison(g, who, time, z, y):
    train = g == "train"
    w = weights(who[train])
    d = blocks(time, z)
    losses = {}
    for key in ("envelope", "past", "sound"):
        m = HistGradientBoostingClassifier(
            max_iter=80,
            max_leaf_nodes=7,
            learning_rate=0.05,
            l2_regularization=2,
            early_stopping=False,
            random_state=153,
        )
        m.fit(d[key][train], y[train], sample_weight=w / w.mean())
        p = m.predict_proba(d[key])[:, 1]
        losses[key] = loss(y, p)
    out = {}
    for name in ["test", "recovered", "video"]:
        idx = g == name
        out[name] = {
            key: summary(aggregate(who[idx], losses[key][idx] - losses["sound"][idx]))
            for key in ["past", "envelope"]
        }
    return out


def main():
    data = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] != "named"
    ]
    out = {}
    with Run("0153 current versus previous spectra", ["compare"]).stage(
        "compare"
    ) as stage:
        for lead in [0, 1]:
            rows, k, t, y = zip(*trials(data, lead))
            g, who = [np.array([r[key] for r in rows]) for key in ["group", "who"]]
            z = np.stack([r["early"][i - 3 : i] for r, i in zip(rows, k)])
            out[f"early-{lead}"] = comparison(g, who, np.array(t), z, np.array(y))
            stage.update(lead + 1, 3)
        data = pickle.loads((PULSE / "features.pkl").read_bytes())
        g, _rid, who, t, x, y, z, _bg = map(np.asarray, zip(*data))
        time = np.column_stack(
            [x, x[:, 0] == 3, x[:, 0] == 4, x[:, 0] == 5, np.log(x[:, 8])]
        )
        out["pulse"] = comparison(g, who, time, z, y[:, 0])
        stage.update(3, 3)
    print(out)
    (HERE / "trees.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
