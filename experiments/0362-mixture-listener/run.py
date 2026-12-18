"""Score the two trained listeners on the same unaltered natural overlaps."""

from pair_score import evaluate, pool, single  # isort: skip

import json

import numpy as np
from classify import take
from rooks import load
from voice import group_data, read
from wavebank import GROUP, HERE, OUT, SINGLE


def main():
    _, groups = load()
    data = read()
    with np.load(GROUP / "features.npz", allow_pickle=False) as z:
        raw = dict(z)
    rng = np.random.default_rng(362)
    results, stats = {}, []
    for year in (2020, 2022):
        g = groups[year]
        part = take(raw, year)
        with np.load(OUT / f"pred-{year}.npz", allow_pickle=False) as z:
            predictions = dict(z)
        with np.load(GROUP / f"pred-{year}.npz", allow_pickle=False) as z:
            predictions["voice"] = z["voice"]
        row, res = evaluate(g, part, predictions, predictions["covered"], rng)
        stats.append(res)
        solo, y = group_data(data, g, year)
        individual = {k: predictions[k + "_single"] for k in ("mixed", "alone")}
        with np.load(SINGLE / f"scores-{year}.npz", allow_pickle=False) as z:
            individual["voice"] = z["all"]
        row["single"] = single(y, solo["date"], individual)
        results[str(year)] = row
        print(year, row["means"], row["subsets"]["all"]["mixed"])
    results["pooled"] = pool(results, stats)
    print(results["pooled"])
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
