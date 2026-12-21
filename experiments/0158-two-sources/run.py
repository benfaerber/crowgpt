"""Mix fixed recordings. No focal bird changes its behavior."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0156-solo-and-exchange"))
from common import DATA, interval, samples, scan, variation
from measure import features, stream

OUT = DATA / HERE.name


def align(x, ticks):
    env = scan.events(scan.power(x))[1]
    starts = []
    for i, t, c in stream.proposals(env):
        tri = t[i - 2 : i + 1]
        err = np.max(abs(ticks - tri))
        if t[i] >= ticks[0] - 10 and t[i] <= ticks[-1] + 15:
            starts.append((err, tri))
    if not starts:
        return None, None
    err, near = min(starts, key=lambda r: r[0])
    return (near if err <= 10 else None), starts[0][1]


def prepare():
    src = {r["id"]: r for r in features.solo()}
    out = []
    for r in pickle.loads((features.OUT / "features.pkl").read_bytes()):
        if not 3 <= len(r["spans"]) <= 5:
            continue
        t = np.array([a for a, b in r["spans"][:3]])
        if np.max(np.diff(t)) > 110:
            continue
        y = features.load(src[r["id"]])
        start = t[0] * 160
        n = (t[-1] + 85) * 160
        # Place the first onset at two seconds, keeping up to 400 ms of real leading sound.
        clip = np.zeros(6 * 16000, dtype="f")
        raw = y[max(0, start - 6400) : n]
        a = 32000 - min(start, 6400)
        clip[a : a + len(raw)] = raw
        clip /= np.max(abs(clip))
        ticks = t - t[0] + 200
        z = samples(clip, ticks)
        out.append(
            {
                "rid": r["id"],
                "bird": r["bird"],
                "date": r["date"],
                "clip": clip,
                "t": ticks,
                "z": z,
            }
        )
    return out


def summary(rows, key, base):
    g = defaultdict(list)
    values = []
    for r in rows:
        if r.get(key) is None or r.get(base) is None:
            continue
        g[r["date"]].append(r[key] - r[base])
        values.append((r[base], r[key]))
    if not g:
        return {"n": 0}
    return {
        "n": len(values),
        "dates": len(g),
        "means": np.mean(values, axis=0).tolist(),
        "delta": interval([np.mean(v) for v in g.values()]),
    }


def value(x, t):
    return float(variation(samples(x, t)))


def mix(i):
    r = solos[i]
    rng = np.random.default_rng(158 + i)
    partners = [s for s in solos if s["bird"] != r["bird"] and s["date"] != r["date"]]
    s = partners[rng.integers(len(partners))]
    lag = int(rng.integers(-32, 33))
    other = np.roll(s["clip"], lag * 160)
    t = r["t"]
    dry = r["clip"]
    near, first = align(dry, t)
    out = {
        "rid": r["rid"],
        "date": r["date"],
        "partner": s["rid"],
        "lag": lag,
        "base": value(dry, t),
        "detected": value(dry, near + 2) if near is not None else None,
        "first": value(dry, first + 2) if first is not None else None,
    }
    for name, gain in [("faint", 0.25), ("middle", 0.5), ("equal", 1)]:
        merged = dry + gain * other
        out[name] = value(merged, t)
        out[name + "_frozen"] = value(merged, near + 2) if near is not None else None
        match, initial = align(merged, t)
        out[name + "_aligned"] = (
            value(merged, match + 2) if match is not None and near is not None else None
        )
        out[name + "_first"] = (
            value(merged, initial + 2)
            if initial is not None and first is not None
            else None
        )
    # Place the second sound entirely after all three analysis windows.
    delayed = dry + np.pad(s["clip"], (int(t[-1] - t[0] + 70) * 160, 0))[: len(dry)]
    out["delayed"] = value(delayed, t)
    assert out["delayed"] == out["base"]

    # Same timing, different third sound. Use the first two unchanged feature rows.
    def replace(q):
        z = r["z"].copy()
        z[2] = q["z"][2]
        return float(variation(z))

    out["swap"] = replace(s)
    same = [q for q in solos if q["bird"] == r["bird"] and q["date"] != r["date"]]
    if same:
        out["same"] = replace(same[rng.integers(len(same))])
    return out


def main():
    global solos
    from concurrent.futures import ProcessPoolExecutor

    solos = prepare()
    rows = []
    with (
        scan.Run("0158 synthetic mixtures", ["combine"]).stage("combine") as stage,
        ProcessPoolExecutor(8) as pool,
    ):
        for i, r in enumerate(pool.map(mix, range(len(solos)), chunksize=4), 1):
            rows.append(r)
            if i % 30 == 0 or i == len(solos):
                stage.update(i, len(solos))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "mixtures.json").write_text(json.dumps(rows))
    out = {}
    for key in ["faint", "middle", "equal", "delayed", "swap", "same"]:
        out[key] = summary(rows, key, "base")
        if key in ["faint", "middle", "equal"]:
            out[key + "_frozen"] = summary(rows, key + "_frozen", "detected")
            out[key + "_aligned"] = summary(rows, key + "_aligned", "detected")
            out[key + "_first"] = summary(rows, key + "_first", "first")
    out["different_vs_same"] = summary(rows, "swap", "same")
    out["equal"]["higher"] = sum(r["equal"] > r["base"] for r in rows)
    out["equal"]["birds"] = len({s["bird"] for s in solos})
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
    for k, v in out.items():
        print(k, v["n"], np.round(v["means"], 3), np.round(v["delta"], 3))


if __name__ == "__main__":
    main()
