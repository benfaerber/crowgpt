"""Compare partner timing with other-date answers and the named birds' typical pace."""

import json
import pickle
from collections import defaultdict

import numpy as np
from sheets import HERE, F, examples

NECKLACE = {"02", "07", "08", "19", "22", "61"}


def compare(rows, direction=False):
    by = defaultdict(list)
    for r in rows:
        by[r["role"] if direction else "any"].append(r)
    obs = []
    expected = []
    unique = {}
    for group, g in by.items():
        for r in g:
            other = [q for q in g if q["date"] != r["date"]]
            if not other:
                continue
            obs.append(abs(r["x"] - r["y"]))
            expected.append(np.mean([abs(r["x"] - q["y"]) for q in other]))
            unique.setdefault(r["date"], (group, r["x"], r["y"]))
    rng = np.random.default_rng(159)
    keep = list(unique.values())
    actual = sum(abs(a - b) for _, a, b in keep)
    dist = np.zeros(20000)
    for group in by:
        pairs = [(a, b) for c, a, b in keep if group == c]
        if pairs:
            a, b = np.array(pairs).T
            dist += abs(a - b[rng.random((len(dist), len(b))).argsort(axis=1)]).sum(1)
    return {
        "n": len(obs),
        "dates": len(keep),
        "paired_ms": np.mean(obs) * 10,
        "other_dates_ms": np.mean(expected) * 10,
        "unique_observed_ms": 10 * actual / len(keep),
        "unique_shuffled_ms": 10 * dist.mean() / len(keep),
        "p_smaller": (1 + int((dist <= actual + 1e-8).sum())) / 20001,
    }


def main():
    seconds = json.loads((HERE / "seconds.json").read_text())
    rows = []
    for r, t in zip(examples(), seconds, strict=True):
        if not t:
            continue
        rows.append(
            {
                "key": r["name"],
                "date": r["date"],
                "pair": r["group"] == "pair",
                "role": int(r["name"] in NECKLACE),
                "x": r["pace"],
                "last": r["a"][-1] - r["a"][-2],
                "y": t,
                "gap": r["gap"],
            }
        )
    named = [r for r in rows if r["pair"]]
    out = {
        "all": compare(rows),
        "within_species": compare([r for r in rows if r["key"] != "58"]),
        "quick": compare([r for r in rows if r["gap"] <= 200]),
        "last": compare([r | {"x": r["last"]} for r in rows]),
        "named": compare(named, True),
    }
    solo = pickle.loads((F.OUT / "features.pkl").read_bytes())

    def typical(r, bird):
        return np.median(
            [
                q["spans"][1][0] - q["spans"][0][0]
                for q in solo
                if q["bird"] == bird
                and q["date"] != r["date"]
                and 2 <= len(q["spans"]) <= 5
                and q["spans"][1][0] - q["spans"][0][0] <= 150
            ]
        )

    norm = [
        r
        | {
            "x": r["x"] - typical(r, F.PAIR[1 - r["role"]]),
            "y": r["y"] - typical(r, F.PAIR[r["role"]]),
        }
        for r in named
    ]
    out["relative"] = compare(norm, True)
    out["forecast"] = {
        "usual_ms": 10 * np.mean([abs(r["y"]) for r in norm]),
        "copy_ms": out["named"]["paired_ms"],
        "copy_deviation_ms": out["relative"]["paired_ms"],
        "halfway_ms": 10 * np.mean([abs(r["y"] - 0.5 * r["x"]) for r in norm]),
    }
    stereo = [
        {"date": r["who"], "x": r["pace"], "y": r["h"][1][0] - r["b"]}
        for k in [0, 1]
        for r in json.loads(
            (
                F.DATA / "experiments/0151-stereo-entries" / f"entries{k}.json"
            ).read_text()
        )
    ]
    out["stereo_by_recordist"] = compare(stereo)
    for key, s in out.items():
        print(key, *[round(v, 3) for v in s.values()])
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
