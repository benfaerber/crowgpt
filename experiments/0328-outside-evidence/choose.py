"""Choose representation and ridge on development birds only, and freeze them."""

import json
import os
import sys
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from colony import DEVELOPMENT, HERE, OUT, Colony  # noqa: E402
from rule import REPRESENTATIONS, RIDGES, LeaveOneBirdOut, Rule, Table  # noqa: E402

CHOSEN = HERE / "chosen.json"


def load():
    with np.load(OUT / "sounds.npz") as sounds:
        return Table(Colony().openings, dict(sounds))


class Choice:
    def __init__(self, table):
        self.test = LeaveOneBirdOut(table, DEVELOPMENT, DEVELOPMENT)

    def grid(self, answered=None, wait=None):
        fair = self.test.fair(answered, wait)
        return [{"representation": name, "ridge": ridge,
                 "score": float(fair.each(self.test.scores(Rule(name, ridge), answered, wait)).mean())}
                for name in REPRESENTATIONS for ridge in RIDGES]

    def best(self, answered=None, wait=None):
        return max(self.grid(answered, wait), key=lambda g: g["score"])


def main():
    grid = Choice(load()).grid()
    best = max(grid, key=lambda g: g["score"])
    CHOSEN.write_text(json.dumps({"chosen": best, "grid": grid}, indent=1))
    for g in grid:
        print(g)
    print("chosen", best)


if __name__ == "__main__":
    main()
