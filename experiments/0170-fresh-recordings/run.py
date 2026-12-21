"""Validation strata and contributor-blocked hidden boundary checks."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "0168-hidden-boundaries")
)
from blind import measure
from extract import HERE, OUT
from order import summary


def slowing(files):
    store = []
    for f in files:
        obs = []
        for x in f["series"]:
            if x["n"] < 4:
                continue
            d = np.diff(x["a"])
            obs.append([0.5 + 0.5 * np.sign(d[-1] - d[0]), 10 * (d[-1] - d[0])])
        if obs:
            store.append((f["who"], len(obs), np.mean(obs, axis=0)))
    return summary(store)


def main():
    rows = pickle.loads((OUT / "blocks.pkl").read_bytes())
    out = {}
    for name, files in [
        ("all", rows),
        ("long", [r for r in rows if r["group"] == "long"]),
        ("new", [r for r in rows if r["group"] == "new"]),
        ("unseen", [r for r in rows if not r["known"]]),
    ]:
        pulse = [r | {"series": r["pulse"]} for r in files if r["pulse"]]
        out[name] = {
            "recordings": len({r["rid"][0] for r in files}),
            "blocks": len(files),
            "slowing": slowing(files),
            "primary": measure(files),
            "masked": measure(files, 1, 1),
            "pulse": measure(pulse),
            "pulse_masked": measure(pulse, 1, 1),
            "strong": measure(pulse, rule="strong"),
        }
        for k, g in out[name].items():
            if isinstance(g, dict) and g:
                print(name, k, g["people"], g["pairs"], np.round(g["delta"], 3))
    groups = defaultdict(list)
    for r in rows:
        if r["group"] == "new":
            groups[r["species"]].append(r)
    by = {s: slowing(g) for s, g in groups.items()}
    vals = [r["delta"][0] for r in by.values() if "delta" in r]
    out["species"] = by
    out["equal_species"] = {
        "n": len(vals),
        "positive": int(sum(v > 0 for v in vals)),
        "mean": float(np.mean(vals)) if vals else None,
    }
    print(out["equal_species"])
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
