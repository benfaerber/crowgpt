import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0180-unseen-named-calls"))
sys.path.insert(0, str(HERE.parent / "0178-tempo-and-identity"))
from identity import F, pair, save
from validation import display, evaluate, series

if __name__ == "__main__":
    first, extra, feat = series()
    others = [r for r in first + extra if r["bird"] not in F.PAIR]
    out = {}
    for key, a, b in [
        ("across", pair(first), others),
        ("reverse", others, pair(first + extra)),
    ]:
        result, pred = evaluate(a, b, feat)
        display(key, result)
        by_bird = {}
        for bird in sorted({r["bird"] for r in b}):
            idx = [i for i, r in enumerate(b) if r["bird"] == bird]
            sex = b[idx[0]]["sex"] == "female"
            by_bird[bird] = {
                "n": len(idx),
                "accuracy": {k: np.mean((v[idx] > 0) == sex) for k, v in pred.items()},
            }
        result["by_bird"] = by_bird
        result["identity_weighted"] = {
            k: np.mean([r["accuracy"][k] for r in by_bird.values()]) for k in pred
        }
        out[key] = result
    save(HERE / "results.json", out)
