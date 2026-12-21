"""Search for the first response without access to annotations or identity order."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0188-solo-or-duet"))
from duet import F, both, candidates, rule, save, series, train_gate
from identity import pair
from timing import ROWS, marked


def locate(r, train, feat, model):
    y = F.load(ROWS[r["rid"]])
    env = F.detect(F.power(y))[0]
    v = [s for s in candidates(env) if s[1] - s[0] >= 9]
    if len(v) < 2:
        return {}
    x = np.array(both(y, [[s] for s in v]))
    z = rule(
        train,
        [{"id": i} for i in range(-len(x), 0)],
        feat | {i: {"spectrum": t} for i, t in enumerate(x, -len(x))},
        "spectrum",
    )
    keep = model.predict(x).astype(bool) if model else np.ones(len(x), bool)
    if keep.sum() < 2:
        return {}
    level = np.array([env[a:b].max() for a, b in v])[keep]
    t = np.array([a for a, b in v])[keep]
    x = x[keep]
    step = np.arange(1, len(x))
    mean = np.cumsum(x - x.mean(0), axis=0)[:-1]
    delta = {
        "timbre": np.linalg.norm(np.diff(x, axis=0), axis=1),
        "level": abs(np.diff(level)),
        "gap": np.diff(t),
        "change": np.linalg.norm(mean, axis=1) / np.sqrt(step * (len(x) - step)),
        "voice": abs(np.diff(z[keep])),
    }
    dist = abs(t[1:] - r["b"])
    return {
        **{k: float(dist[np.argmax(v)]) for k, v in delta.items()},
        "optimal": float(dist.min()),
        "chance": dist,
    }


def main():
    first, _, feat = series()
    rows = list(marked())
    days = {r["date"] for r in rows}
    train = [r for r in pair(first) if r["date"] not in days]
    out = {"train": len(train)}
    for tag, model in [("filtered", train_gate(train, feat)), ("local", None)]:
        eligible = [r for r in rows if "b" in r]
        guesses = [locate(r, train, feat, model) for r in eligible]
        for key in ["pair", "additional", "after", "overlap", "all"]:
            g = [
                p
                for r, p in zip(eligible, guesses)
                if key in (r["group"], "all", "after" if r["gap"] > 6 else "overlap")
            ]

            def count(m, g=g):
                return {
                    k: sum(float(np.mean(p[k] <= m)) for p in g if p)
                    for k in next(p for p in g if p)
                }

            out[tag + "_" + key] = {
                "n": len(g),
                "found": sum(bool(p) for p in g),
                "near": count(15),
                "wide": count(30),
            }
            print(tag, key, len(g), count(15))
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
