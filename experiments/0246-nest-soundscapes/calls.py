"""Reference axes learned off-site, and metrics for individual soundscapes."""

import json
import sys

import numpy as np
from nest import HERE, LENGTH, OUT, SR, Run, arrays, data
from scipy.signal import find_peaks

sys.path.insert(0, str(HERE.parent / "0245-second-gesture-model"))
from twodecks import decks, display_model

# isort: split
from marked import save
from scores import base
from voice_transfer import hand_models, unit


def models():
    marked = [r | {"adult": r["age"] == "adult"} for r in base()]
    h = [
        r
        | {
            k: bool(r["flags"].get(k))
            for k in ["mob", "rattle", "scold", "alert", "softSong"]
        }
        for r in data()[0]
    ]
    return (
        hand_models()
        | {
            "display1": display_model(decks()[0]),
            "display2": display_model(decks()[1]),
            "adult": unit(marked, label="adult"),
            "beg": unit(marked),
            "young": unit([r for r in marked if not r["adult"]]),
        }
        | {
            k: unit(h, "x", k)
            for k in ["mob", "rattle", "scold", "alert", "softSong"]
            if any(r[k] for r in h)
        }
    )


def project(k):
    if k == 2:
        assert (HERE / "LOCK.md").is_file()
    dest = OUT / f"scores{k}.npz"
    if not dest.is_file():
        m = models()
        blocks = []
        n = json.loads((OUT / f"day{k}.json").read_text())["seconds"]
        with Run(f"0246 day {k} projections", ["score"]).stage("score") as stage:
            for t, db, x in arrays(k):
                blocks.append(
                    {"t": t + LENGTH / (2 * SR), "level": db}
                    | {key: z.decision_function(x) for key, z in m.items()}
                )
                stage.update(int(t[-1]), int(n))
        result = {s: np.concatenate([b[s] for b in blocks]) for s in blocks[0]}
        tmp = dest.with_suffix(".tmp.npz")
        np.savez(tmp, **result)
        tmp.replace(dest)
    return dict(np.load(dest))


def summary(k):
    r = project(k)
    names = [s for s in r if s != "t"]
    p = [0, 5, 25, 50, 75, 90, 95, 99, 99.9, 100]
    pct = {s: np.percentile(r[s], p) for s in names}
    corr = np.corrcoef([r[s] for s in names])
    print("percentiles", p)
    for s in names:
        print(f"{s:16}", np.round(pct[s], 3))
    print(names, np.round(corr, 2), sep="\n")
    for s in ["reviewed", "display1", "adult", "any_crow", "rattle", "level"]:
        ix = find_peaks(r[s], distance=120)[0]
        top = ix[np.argsort(-r[s][ix])[:8]]
        print(s, np.round(r["t"][top], 1))
    save(
        OUT / f"summary{k}.json",
        {"p": p, "percentiles": pct, "names": names, "r": corr},
    )


if __name__ == "__main__":
    summary(int(sys.argv[1]))
