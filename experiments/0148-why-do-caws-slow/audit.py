"""Exploratory check for an initial-pace explanation of the rest contrast."""

import json
import pickle
from collections import defaultdict
from itertools import combinations

import numpy as np
from run import HERE, OUT, aggregate, slope, summary


def audit(rows):
    cells = defaultdict(list)
    for r in rows:
        if r["n"] >= 4 and np.isfinite(r["before"]):
            cells[r["rid"], r["n"]].append(r)
    g = defaultdict(list)
    for cell in cells.values():
        for a, b in combinations(sorted(cell, key=lambda r: r["before"]), 2):
            if b["before"] - a["before"] < 100:
                continue
            ia, ib = [10 * np.diff(r["spans"][:, 0]) for r in (a, b)]
            for tag, use in [
                ("all", True),
                ("close_pace", abs(ib[0] - ia[0]) <= 50),
                ("both_clean", a["clean"] and b["clean"]),
                ("short_rest", b["before"] < 1000),
            ]:
                if use:
                    g[tag].append(
                        (
                            a["who"],
                            ib[0] - ia[0],
                            ib[-1] - ia[-1],
                            slope(ib) - slope(ia),
                            slope(ib[1:]) - slope(ia[1:]),
                        )
                    )
    out = {}
    for tag, group in g.items():
        names, *cols = zip(*group)
        out[tag] = {"pairs": len(group)}
        for k, col in zip(
            ["opening", "last", "slope", "slope_excluding_opening"], cols
        ):
            out[tag][k] = summary(aggregate(names, col))
    return out


if __name__ == "__main__":
    with (OUT / "sequences.pkl").open("rb") as f:
        data = pickle.load(f)
    results = {
        g: audit([r for r in data if r["group"] == g])
        for g in ["test", "train", "video", "recovered"]
    }
    (HERE / "audit.json").write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n"
    )
    for key, r in results["test"].items():
        print(key, r["pairs"], r["slope"], r["slope_excluding_opening"])
