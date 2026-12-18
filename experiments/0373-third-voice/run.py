"""Evaluation with fixed development and additional paths."""

from larger import HERE, settings  # isort: skip

import json

import numpy as np
from group_scores import contrasts, holm, identify, score, tally
from held import archive
from twotimes import YEARS


def read(batch, y):
    truth = archive(batch.dest / f"reference-{y}.npz")
    prediction = archive(batch.dest / f"frozen-{y}.npz")
    for key in ["stem", "start", "end"]:
        np.testing.assert_array_equal(truth[key], prediction[key])
    for key in ["mixed", "alone"]:
        a = prediction[key]
        assert a.shape == truth["names"].shape and np.all((0 <= a) & (a <= 1))
    return {**truth, **prediction}


def summary(values, rng):
    extra = [r for data in values for r in contrasts(data)]
    swaps = [r for data in values for r in contrasts(data, True)]
    return {
        "sizes": tally(values),
        "identify": identify(values, rng),
        "guard": identify(values, rng, "guard", False),
        "qualified": identify(values, rng, "qualified", False),
        "extra": score(extra, rng),
        "shorter_triple_post_hoc": score([r for r in extra if r.metrics[1] == 0], rng, False),
        "longer_triple_post_hoc": score([r for r in extra if r.metrics[1] == 1], rng, False),
        "swap": score(swaps, rng, False),
        "swap_guard": score([r for r in swaps if r.guarded], rng, False),
        "swap_apart": score([r for r in swaps if r.separated], rng, False),
        "swap_guard_apart": score([r for r in swaps if r.guarded and r.separated], rng, False),
    }


def evaluate(batch):
    rng = np.random.default_rng(373)
    values = [read(batch, y) for y in YEARS]
    results = {"pooled": summary(values, rng)}
    for i, name in enumerate(["A", "B"]):
        results[name] = summary([values[i]], rng)
    one, two = results["pooled"]["identify"], results["pooled"]["extra"]
    one["holm_p"], two["holm_p"] = holm([one.get("p", 1), two.get("p", 1)])
    return results


if __name__ == "__main__":
    batch = settings()
    path = HERE / ("results.json" if batch.dev else "additional.json")
    report = evaluate(batch)
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for group, row in report.items():
        print(group, row["identify"], row["extra"], row["swap"])
