"""Which direction is forward, when only the middle onset intervals survive?"""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
import itertools

from sequences import MAIN, OUT, load, scan


def pulse_files(data, limit):
    for who, rid, half, kind, t, v, ok in data:
        edges = np.r_[0, np.flatnonzero(np.diff(t) > limit) + 1, len(t)]
        seq = []
        for i, j in itertools.pairwise(edges):
            if (
                j - i < 4
                or t[i] < 151 + limit
                or np.ptp(v[i:j]) > 10
                or np.min(np.diff(t[i:j])) < 30
            ):
                continue
            seq.append({"a": t[i:j], "n": j - i, "species": ok[i:j].all()})
        if seq and half:
            yield {"who": who, "rid": rid, "species": kind, "pulse": seq}


def sign(v):
    return 0.5 + 0.5 * np.sign(v)


def stats(x, trim):
    d = np.diff(x["a"]) * 10
    sl = slice(trim, len(d) - trim)
    u = d[sl]
    xx = np.arange(len(u)) - (len(u) - 1) / 2
    w = xx / (xx @ xx)
    result = [
        sign(d[-1] - d[0]),
        sign(u[-1] - u[0]),
        u[-1] - u[0],
        sign(w @ u if abs(w @ u) > 1e-7 else 0),
        w @ u,
    ]
    if "b" in x:
        a, b = x["a"], x["b"]
        for t in [b, (a + b) / 2, x["rise"]]:
            z = np.diff(t)[sl]
            result.append(sign(z[-1] - z[0]))
        dur = 10 * (b - a)[:-1][sl]
        result.extend([w @ dur, w @ (u - dur)])
    return result


def evaluate(files, minimum, trim, mode="all", min_people=1):
    by = defaultdict(lambda: defaultdict(list))
    sizes = defaultdict(int)
    for f in files:
        rows = []
        for x in f["pulse" if mode in ("pulse", "strong") else "series"]:
            if x["n"] < minimum:
                continue
            if mode == "strong" and not x["species"]:
                continue
            if mode == "clean" and not x["clean"]:
                continue
            if mode == "regular" and not (x["regular"] and x["similar"]):
                continue
            rows.append(stats(x, trim))
        if rows:
            by[f["species"]][f["who"]].append(np.mean(rows, axis=0))
            sizes[f["species"]] += len(rows)
    keep = [s for s in by if len(by[s]) >= min_people]
    if not keep:
        return {}
    people = sorted({p for s in keep for p in by[s]})
    ids = {p: i for i, p in enumerate(people)}
    draws = np.random.default_rng(172).exponential(size=(5000, len(ids)))
    species = {}
    estimates = []
    sims = []
    for s in keep:
        v = np.array([np.mean(rows, axis=0) for rows in by[s].values()])
        w = draws[:, [ids[p] for p in by[s]]]
        sim = w @ v / w.sum(axis=1, keepdims=True)
        sims.append(sim)
        estimates.append(v.mean(0))
        species[s] = {
            "runs": sizes[s],
            "people": len(v),
            "accuracy": [
                v[:, 1].mean(),
                *np.quantile(sim[:, 1], [0.025, 0.975]).tolist(),
            ],
        }
    names = [
        "full",
        "accuracy",
        "change_ms",
        "slope_direction",
        "slope_ms",
        "offset",
        "midpoint",
        "rise",
        "duration_slope",
        "gap_slope",
    ]
    lo, hi = np.quantile(np.mean(sims, axis=0), [0.025, 0.975], axis=0)
    return {
        "runs": sum(sizes[s] for s in keep),
        "people": len(ids),
        "species": species,
        "scores": {
            key: [a, b, c]
            for key, a, b, c in zip(names, np.mean(estimates, axis=0), lo, hi)
        },
    }


def main():
    orig = [r for r in load() if r["group"] != "video"]
    fresh = pickle.loads(
        (scan.DATA / "experiments/0170-fresh-recordings/blocks.pkl").read_bytes()
    )
    extra = [r for r in fresh if r["group"] == "new"]
    data = pickle.loads((OUT / "pulses.pkl").read_bytes())
    sets = {
        "train": [f for f in orig if f["species"] == MAIN and f["group"] == "train"],
        "test": [f for f in orig if f["species"] == MAIN and f["group"] == "test"],
        "raven": [f for f in orig if f["species"] == "common-raven"],
        "extra": extra,
        "others": [f for f in orig if f["species"] != MAIN],
        "pooled": orig + extra,
    }
    out = {}
    for tag, files in sets.items():
        for name, n, trim, mode in [
            ("full", 4, 0, "all"),
            ("trim", 6, 1, "all"),
            ("clean", 6, 1, "clean"),
            ("regular", 6, 1, "regular"),
            ("double", 8, 2, "all"),
        ]:
            out[tag + "_" + name] = evaluate(files, n, trim, mode, 5)
    for limit in [95, 120, 150]:
        files = list(pulse_files(data, limit))
        for slug, tag in [(MAIN, "test"), ("common-raven", "raven")]:
            subset = [f for f in files if f["species"] == slug]
            for mode in ["pulse", "strong"]:
                out[f"{tag}_{mode}_{limit}"] = evaluate(subset, 6, 1, mode)
    for mode in ["pulse", "strong"]:
        out["extra_" + mode] = evaluate(extra, 6, 1, mode, 5)
    for k, r in out.items():
        if r:
            print(
                k,
                r["runs"],
                r["people"],
                len(r["species"]),
                round(r["scores"]["full"][0], 3),
                np.round(r["scores"]["accuracy"], 3),
                np.round(r["scores"]["slope_ms"], 1),
            )
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
