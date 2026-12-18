"""Group audit of mistakes from 0357."""

from groupcheck import HERE, evaluate  # isort: skip

import json

import numpy as np
from confidence import INPUT, OUT
from rooks import load

if __name__ == "__main__":
    with np.load(OUT / "candidates.npz", allow_pickle=False) as z:
        results = evaluate(INPUT, dict(z), *load())
    assert results["primary"]["pooled"]["errors"] == 47
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
