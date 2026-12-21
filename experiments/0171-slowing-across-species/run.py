"""Equal species and contributor weights with contributors shared across species."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
from sequences import load, scan


def measurements(r, mode):
    d = np.diff(r["a"]) * 10
    i = 2 if mode == "fourth" else -1
    change = d[i] - d[0]
    values = [0.5 + 0.5 * np.sign(change), change, np.log(d[i] / d[0])]
    if mode in ("pulse", "strong"):
        return values
    a, b = r["a"], r["b"]
    for t in ((a + b) / 2, b, r["rise"]):
        v = np.diff(t)
        values.append(0.5 + 0.5 * np.sign(v[i] - v[0]))
    dur = (b - a)[:-1] * 10
    gap = (a[1:] - b[:-1]) * 10
    assert change == dur[i] - dur[0] + gap[i] - gap[0]
    return values + [
        gap[i] - gap[0],
        dur[i] - dur[0],
        10 * (r["w6"][:-1][i] - r["w6"][0]),
    ]


def pool(files, mode):
    stats = defaultdict(lambda: defaultdict(list))
    n = defaultdict(int)
    for f in files:
        rows = f["pulse"] if mode in ("pulse", "strong") else f["series"]
        g = []
        for r in rows:
            if r["n"] < 4:
                continue
            if mode == "clean" and not r["clean"]:
                continue
            if mode == "strong" and not r["species"]:
                continue
            if mode == "long" and r["n"] < 6:
                continue
            g.append(measurements(r, mode))
        if g:
            stats[f["species"]][f["who"]].append(np.mean(g, axis=0))
            n[f["species"]] += len(g)
    out = {}
    names = [
        "slower",
        "change_ms",
        "log_ratio",
        "midpoint",
        "offset",
        "half_height",
        "gap_ms",
        "duration_ms",
        "width_ms",
    ]
    for minimum in [1, 5, 10]:
        keep = [s for s, by in stats.items() if len(by) >= minimum]
        if not keep:
            continue
        ids = sorted({w for s in keep for w in stats[s]})
        rng = np.random.default_rng(171)
        draws = rng.exponential(size=(5000, len(ids)))
        estimates = []
        boot = []
        parts = {}
        for s in keep:
            data = np.array([np.mean(v, axis=0) for v in stats[s].values()])
            weight = draws[:, [ids.index(w) for w in stats[s]]]
            est = data.mean(0)
            b = weight @ data / weight.sum(1, keepdims=True)
            estimates.append(est)
            boot.append(b)
            parts[s] = {
                "n": n[s],
                "people": len(data),
                "slower": [
                    float(est[0]),
                    *np.quantile(b[:, 0], [0.025, 0.975]).tolist(),
                ],
                "ms": float(est[1]),
            }
        values = np.mean(estimates, axis=0)
        lo, hi = np.quantile(np.mean(boot, axis=0), [0.025, 0.975], axis=0)
        result = {
            "species": len(keep),
            "contributors": len(ids),
            "runs": sum(n[s] for s in keep),
            "positive": int(sum(v[0] > 0.5 for v in estimates)),
            "scores": {key: [m, l, h] for key, m, l, h in zip(names, values, lo, hi)},
        }
        if minimum == 1:
            result["by_species"] = parts
        out[str(minimum)] = result
    return out


def main():
    files = pickle.loads(
        (scan.DATA / "experiments/0170-fresh-recordings/blocks.pkl").read_bytes()
    )
    extra = [r for r in files if r["group"] == "new"]
    orig = [r for r in load() if r["group"] != "video" and r["species"] != scan.MAIN]
    out = {}
    for tag, rows in [
        ("additional", extra),
        ("original_others", orig),
        ("new_recordists", [f for f in extra if not f["known"]]),
    ]:
        for mode in ["all", "fourth", "clean", "long"] + (
            [] if tag == "original_others" else ["pulse", "strong"]
        ):
            result = pool(rows, mode)
            out[tag + "_" + mode] = result
            for k, d in result.items():
                if k == "5" or (k == "1" and tag != "original_others"):
                    print(
                        tag,
                        mode,
                        k,
                        d["runs"],
                        d["contributors"],
                        d["positive"],
                        d["species"],
                        np.round(d["scores"]["slower"], 3),
                        np.round(d["scores"]["change_ms"], 1),
                    )
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
