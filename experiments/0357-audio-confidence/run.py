"""Estimate which raw-audio links have both voices right on held-out dates."""

from confidence import HERE, INPUT, OUT, crossfit, inputs  # isort: skip

import json

import numpy as np
from crowgpt.progress import Run
from precision import evaluate, training
from rooks import load
from stream import roster


def main():
    OUT.mkdir(exist_ok=True)
    run = Run("0357 Prioritize automatically found caller changes", ["candidates", "fit"])
    with run.stage("candidates") as stage:
        files, groups = load()
        view, refs = training(inputs(INPUT), files, groups, roster())
        assert set(refs) == {s[:8] for s in roster()}
        stage.update(1, 1)
    with run.stage("fit") as stage:
        view["quality"] = crossfit(view, stage.update)
        np.savez_compressed(OUT / "candidates.npz", **view)
        results = evaluate(view, refs)
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
