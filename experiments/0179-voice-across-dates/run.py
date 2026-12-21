"""Time transfer and matched individual discrimination with clamped feature choices."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "0178-tempo-and-identity")
)
from identity import before, classify, match, pair, rhythm, save
from voice import HERE, features, original

SETS = {
    k: [k]
    for k in [
        "lags",
        "spectrum",
        "pitch",
        "strength",
        "fundamental",
        "noise",
        "background",
        "old",
        "oldbg",
        "duration",
        "count",
    ]
}
SETS["combined"] = ["lags", "spectrum", "pitch", "strength"]


def main():
    feat = features()
    rows = [r for r in original() if r["id"] in feat]
    train = [r for r in pair(rows) if before(r)]
    test = [r for r in pair(rows) if not before(r)]
    result, _pred = classify(train, test, feat, SETS)
    out = {"later": result}
    print(result["train"], result["counts"])
    for name, d in result["scores"].items():
        print(name, np.round(d["accuracy"], 3), d["correct"])
    scales = {
        k: np.maximum(1e-8, np.std([feat[r["id"]][k] for r in train], axis=0))
        for k in SETS
        if k != "combined"
    }
    for key, window in [("matched", None), ("matched_month", 31)]:
        g = match([r for r in rows if rhythm(r)], feat, scales, window)
        print(key, {k: round(v[0], 3) for k, v in g["results"].items()})
        out[key] = g
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
