"""Build past-only predictors, recording eligibility separately from outcomes."""

import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / q) for q in ["0165-rhythm-forecast", "0143-predict-the-pause"]
]
from model import scan
from stream import candidates

OUT = scan.DATA / "experiments" / HERE.name
DROPS = [7, 10, 13]
LANDMARKS = [15, 25, 35]


def fade(z, d):
    below = (np.maximum.accumulate(z) - z) >= d
    hits = np.flatnonzero(below[12:-2] & below[13:-1] & below[14:])
    return int(hits[0] + 14) if len(hits) else -1


def profile(z, k):
    top = z[: k + 1].max()
    return [
        round(float(x), 3)
        for x in [
            top - z[k - 2 : k + 1].mean(),
            z[k - 7 : k - 3].mean() - z[k - 2 : k + 1].mean(),
            (z[: k + 1] >= top - 6).mean(),
            np.argmax(z[: k + 1]),
        ]
    ]


def independent(x, t):
    # Candidate chosen by a separate whole-recording gate within 100 ms.
    j = np.searchsorted(x[:, 0], t - 10)
    if j == len(x) or abs(x[j, 0] - t) > 10 or not 14 <= x[j, 5] <= 80:
        return None
    if j + 1 < len(x) and 14 <= x[j + 1, 5] <= 80:
        return int(x[j + 1, 0] - t) * 10
    return 9999


def make(r, check):
    e = r["env"]
    t, levels, floor = candidates(e)
    last = 0
    history = 0
    for i in np.flatnonzero(np.diff(np.r_[0, t]) > 120):
        if i > last + 1 and t[last + 1] - t[last] <= 110:
            history = int(t[last + 1] - t[last]) * 10
        last = i
        if t[i] < 271:
            continue
        for j in (i, i + 1):
            if j >= len(t) or t[j] - t[i] > 110:
                continue
            a = int(t[j])
            if a + 140 >= len(e):
                continue
            z = e[a : a + 71].astype(float)
            fires = [fade(z, d) for d in DROPS]
            if check and j == i:
                k = fires[1] if fires[1] > 0 else 70
                tt, v, f = candidates(e[: a + k + 1])
                assert (
                    np.array_equal(tt[: j + 1], t[: j + 1])
                    and v[j] == levels[j]
                    and f[j] == floor[j]
                )
                assert fade(z[: k + 1], 10) == fires[1]
                check = False
            pop = (
                ("raven" if r["half"] else "raven_dev")
                if r["species"] == "common-raven"
                else ("test" if r["half"] else "train")
            )
            yield {
                "who": r["who"],
                "rid": r["id"],
                "pop": pop,
                "second": j > i,
                "t": a,
                "history": history,
                "interval": int(t[j] - t[i]) * 10,
                "prior": min(int(t[i] - t[i - 1]) if i else int(t[i]), 1000),
                "first": float(levels[j]),
                "snr": float(levels[j] - floor[j]),
                "rise": float(z[9] - z[0]),
                "fires": [k * 10 + 52 if k > 0 else -1 for k in fires],
                "features": [profile(z, k) for k in LANDMARKS],
                "target": int(t[j + 1] - a) * 10 if j + 1 < len(t) else 9999,
                "other": independent(r["x"], a),
                "strong": any(
                    u * 100 <= a + 9 < v * 100 and c >= 0.8 for u, v, c in r["det"]
                ),
            }


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    files = sorted(scan.OUT.glob("[0-9]*.pkl"))
    data = []
    with scan.Run("0166 online timing", ["anchors"]).stage("anchors") as stage:
        for i, p in enumerate(files, 1):
            if i % 250 == 0 or i == len(files):
                stage.update(i, len(files))
            r = pickle.loads(p.read_bytes())
            if r["species"] not in [scan.MAIN, "common-raven"]:
                continue
            data.extend(make(r, True))
    (OUT / "decisions.pkl").write_bytes(pickle.dumps(data))
    print(len(data), len({r["rid"] for r in data}))


def load():
    return pickle.loads((OUT / "decisions.pkl").read_bytes())


if __name__ == "__main__":
    main()
