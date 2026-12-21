"""Check duplicated detections on single-direction controls."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0211-after-the-reply"))
from natural import F, data, process, save

# isort: split
from activity import features, probabilities, templates
from replay import clean, eligible, sound
from split import OUT as SCAN
from split import models, peaks
from turns import sequences

OUT = SCAN.parent / HERE.name


def jobs():
    idx = pickle.loads(
        (OUT.parent / "0160-rhythm-across-pauses/series.pkl").read_bytes()
    )
    series = {r["rid"]: r["series"] for r in idx}
    for half in [0, 1]:
        original = {r["id"]: r for r in eligible(half)}
        for r in data(half):
            a = r["start"] + 25
            b = r["start"] + r["end"] - 25
            targets = []
            for t in series.get(r["id"], []):
                if (
                    t["regular"]
                    and t["similar"]
                    and t["n"] >= 3
                    and a <= t["a"][0]
                    and t["b"][-1] <= b
                ):
                    targets.append(
                        {
                            "kind": "series",
                            "t": t["a"].tolist(),
                            "clean": bool(t["clean"]),
                            "end": int(t["b"][-1]),
                        }
                    )
            orig = original.get(r["id"])
            if orig:
                for side in clean(orig):
                    for t in side:
                        if a <= t["start"] and t["end"] <= b:
                            targets.append(
                                {"kind": "isolated", "t": t["a"], "end": t["end"]}
                            )
            if targets:
                yield r, orig, targets


def compare(t, events):
    z = np.array([[any(abs(u - v) <= 10 for v in s) for u in t] for s in events])

    def train(x):
        return bool((x[:-2] & x[1:-1] & x[2:]).any())

    return {
        "n": len(t),
        "hit": int(z.any(0).sum()),
        "both": int(z.all(0).sum()),
        "twice": train(z.all(0)),
        "once": train(z.any(0)),
        "either": bool(train(z[0]) or train(z[1])),
    }


def project(y, q):
    a = q["t"][0]
    seg = y[a * 160 : (a + 20) * 160]
    rms = np.sqrt(np.mean(seg**2, axis=0))
    gains = rms / max(1e-6, np.linalg.norm(rms))
    x = y[(a - 25) * 160 : (q["end"] + 25) * 160]
    # Same normalized waveform in both channels, no stereo direction changes.
    m = x @ gains
    return np.pad(m[:, None] * gains, ((16000, 16000), (0, 0))), gains


def simulate(job):
    r, orig, targets = job
    y = sound(r)
    m = len(y) // 320
    cut = y[: (m - 50) * 160] if r["test"] == 1 else y[(m + 50) * 160 :]
    info = templates(cut, r["refs"])
    model = MODELS[0].get(r["who"], MODELS[1])
    old = [[t for t, l in s] for s in sequences(orig)] if orig else None
    streams = (
        [[(t + r["start"]) for t, l in g] for g in process([r])[0][1]]
        if process([r])
        else [
            [
                a + r["start"]
                for a, b, p, l, q in side
                if any(
                    x * 100 <= p + r["start"] < v * 100 and prob >= 0.3
                    for x, v, prob in r["det"]
                )
            ]
            for side in r["events"]["0.5"]
        ]
    )
    rows = []
    for t in targets:
        z, gain = project(y, t)
        x = features(z, info)
        g = probabilities(model, x)
        ev = [[a - 125 + t["t"][0] for a, *_ in peaks(p, s, 0.5)] for s, p in zip(x, g)]
        row = dict(
            id=r["id"],
            who=r["who"],
            half=r["half"],
            test=r["test"],
            species=r["species"],
            gain=gain.tolist(),
            **t,
        )
        row["live"] = compare(t["t"], streams)
        row["fixed"] = compare(t["t"], ev)
        row["events"] = ev
        if old:
            row["old"] = compare(t["t"], old)
        rows.append(row)
    return rows


def main():
    global MODELS
    MODELS = models()
    OUT.mkdir(exist_ok=True, parents=True)
    tasks = list(jobs())
    out = []
    with (
        F.Run("0212 two copies", ["projects"]).stage("projects") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, g in enumerate(pool.map(simulate, tasks), 1):
            out.extend(g)
            stage.update(i, len(tasks))
    save(OUT / "copies.json", out)


if __name__ == "__main__":
    main()
