"""Use rising edges independent of the whole-file energy gate. Fixed follow-up from the first pulse."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, records, summary
from forecasting import compare, forecast
from measure import HERE, Run

sys.path.insert(0, str(HERE.parent / "0143-predict-the-pause"))
from stream import candidates


def split(r, bound):
    env = r["env"]
    t, v, _floor = candidates(env)
    for i in np.flatnonzero(np.diff(np.r_[0, t]) > bound):
        a = t[i]
        # Five onsets are observable even at the maximum permitted spacing.
        if a < 151 + bound or a + 4 * bound + 10 >= len(env) or i + 1 >= len(t):
            continue
        if t[i + 1] - a > bound or abs(v[i] - v[i + 1]) > 8:
            continue
        n = 2
        while n < 5 and i + n < len(t) and t[i + n] - t[i + n - 1] <= bound:
            n += 1
        yield {"n": n, "spans": t[i : i + n, None], "who": r["who"], "rid": r["id"]}


def check(train, test):
    results = {}
    for k in [2, 3]:
        a = [r for r in train if r["n"] >= k + 1]
        b = [r for r in test if r["n"] >= k + 1]
        result, gain, p, y = forecast(a, b, k, "pace", True)
        result.update(
            rows=len(b),
            effect=summary(aggregate([r["who"] for r in b], gain)),
            paired=compare(b, y, p),
        )
        results[k] = result
    return results


def main():
    bounds = [95, 120, 150]
    groups = {k: [[], []] for k in bounds}
    with Run("0147 independent pulse definition", ["split"]).stage("split") as stage:
        i = 0
        for half in range(2):
            for r in records(half):
                for k in bounds:
                    groups[k][half].extend(split(r, k))
                i += 1
                if i % 250 == 0:
                    stage.update(i, 9146)
        stage.update(i, i)
    out = {k: check(*v) for k, v in groups.items()}
    (HERE / "audit.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    for k, v in out.items():
        print(
            k,
            [
                (q, z["rows"], z["auc"], z["effect"]["mean"], z["paired"]["mean"])
                for q, z in v.items()
            ],
        )


if __name__ == "__main__":
    main()
