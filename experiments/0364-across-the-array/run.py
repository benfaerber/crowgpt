"""Evaluate the preregistered colony and two spatial sensitivities."""

import argparse
import json

import numpy as np
from arrival import HERE, OUT
from crowgpt.progress import Run
from location import analyze
from rooks import load


def main(fresh=False):
    _, groups = load()
    name = "additional" if fresh else "original"
    with np.load(OUT / (name + ".npz"), allow_pickle=False) as z:
        full = dict(z)
    rng = np.random.default_rng(364)
    results = {}
    run = Run("0364 Spatial timing comparison on " + name + " dates", ["rank"])
    with run.stage("rank") as stage:
        for j, y in enumerate((2020, 2022)):
            use = np.char.startswith(full["stem"], str(y))
            data = {k: v[use] for k, v in full.items()}
            row = analyze(groups[y], data, rng, lambda i, n, j=j: stage.update(i + j * n, n * 2))
            r = row["primary"]
            if y == 2020:
                row["lead"] = row["stable"]["pass"] and r["rank"] >= 0.70 and r["p"] <= 0.05
            print(y, row["stable"], r["rank"], r["p"], r["counts"])
            results[str(y)] = row
    out = HERE / ("additional.json" if fresh else "results.json")
    out.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--additional", action="store_true")
    main(p.parse_args().additional)
