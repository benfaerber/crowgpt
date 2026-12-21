"""Apply the nested sound contrast to prefix-only pulse proposals."""

import json
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0153-sound-before-silence"))
from measure import LEVEL, PULSE, scan
from models import blocks, overview, predict, stats, tune


def main():
    data = pickle.loads((PULSE / "features.pkl").read_bytes())
    g, rid, who, _t, x, y, features, bg = map(np.asarray, zip(*data))
    y = y.astype(bool)
    time = np.column_stack(
        [x, x[:, 0] == 3, x[:, 0] == 4, x[:, 0] == 5, np.log(x[:, 8])]
    )
    design = blocks(time, features)
    design["background"] = np.column_stack([design["envelope"], bg[:, len(LEVEL) :]])
    train = g == "train"
    test = g == "test"
    assert not set(who[test]) & set(who[train])
    pred = {}
    penalties = {}
    with scan.Run("0154 pause forecast", ["fit"]).stage("fit") as stage:
        for i, (name, z) in enumerate(design.items(), 1):
            model, penalties[name] = tune(z[train], y[train, 0], who[train])
            pred[name] = predict(model, z)
            print(name, penalties[name], flush=True)
            stage.update(i, len(design))
    out = {
        "train": int(train.sum()),
        "penalties": penalties,
        "prefix_checks": len(set(zip(g, rid))),
    }
    # The historical 0143 detector uses 260 ms as a minimum separation.
    # The sound window ends 120 ms before that next candidate is permitted.
    color = features[:, :, len(LEVEL) :]
    scale = np.maximum(color[train].reshape(-1, color.shape[-1]).std(0), 1e-8)
    distance = np.linalg.norm((color[:, 2] - color[:, 1]) / scale, axis=1)
    cutoff = np.median(distance[train])
    out["distance_cutoff"] = float(cutoff)
    subsets = [
        ("test", test, 0),
        ("recovered", g == "recovered", 0),
        ("video", g == "video", 0),
        ("long", test, 1),
        ("loose", test, 3),
        ("similar", test & (distance <= cutoff), 0),
        ("changed", test & (distance > cutoff), 0),
    ]
    for tag, idx, j in subsets:
        p = {name: v[idx] for name, v in pred.items()}
        out[tag] = stats(who[idx], rid[idx], x[idx, 0], y[idx, j], p, tag == "test")
        overview(tag, out[tag])
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
    np.savez(PULSE / "predictions.npz", **pred)


if __name__ == "__main__":
    main()
