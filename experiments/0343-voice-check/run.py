"""Evaluate the locked voice rule and compare nuisance-only alternatives."""

import json
import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

import numpy as np
from crowgpt.progress import Run
from rooks import SECOND, features, load, score
from voice import (
    HERE,
    OUT,
    counts,
    crossfit,
    group_data,
    neighbors,
    network,
    performance,
    read,
)

DRAWS = 99999
MODELS = [
    ("voice", ("ear", "spectrum"), 1.0),
    ("microphone", ("mic_level",), 1.0),
    ("duration", ("length",), 1.0),
    ("background", ("background_ear", "background_spectrum"), 1.0),
    ("half", ("ear", "spectrum"), 0.5),
    ("all", ("ear", "spectrum"), 0.05),
]


def analyze(data, g, year, rng, stage):
    part, y = group_data(data, g, year)
    pairs = neighbors(part)
    all_calls = np.ones(len(y), bool)
    report = {
        "n_days": len(set(part["date"])),
        "n_files": len(set(part["stem"])),
        "manual": network(g, counts(g, pairs, y, all_calls)),
    }
    forecasts = {}
    for n, (model, keys, minimum) in enumerate(MODELS):
        prob, trained = crossfit(part, y, g.size, keys, minimum)
        forecasts[model] = prob
        keep = part["quiet"] >= 0 if model == "background" else all_calls
        out = performance(g, part, y, pairs, prob, trained, keep)
        out["enrollment_pool"] = int(((part["margin"] >= minimum * SECOND) & keep).sum())
        report[model] = out
        print(
            year,
            model,
            round(out["fraction_right"], 3),
            np.round(out["rank"], 3),
            "first",
            out["any_sex_first"],
            "switch",
            out["both_right"],
            out["switches"],
            flush=True,
        )
        stage.update((0 if year == 2020 else len(MODELS)) + n + 1, len(MODELS) * 2, model)
    np.savez_compressed(OUT / f"scores-{year}.npz", **forecasts)
    prob = forecasts["voice"]
    label = prob.argmax(1)
    for suffix, mask in [
        ("confirmed", label == y),
        ("above_half", prob.max(1) >= 0.5),
        ("above_80", prob.max(1) >= 0.8),
        ("has_quiet", part["quiet"] >= 0),
    ]:
        report[suffix] = network(g, counts(g, pairs, label, mask))
    i, j, _lag = pairs
    report["no_repeats"] = network(g, counts(g, pairs[:, y[i] != y[j]], label, all_calls))
    report["only_repeats"] = network(g, counts(g, pairs[:, y[i] == y[j]], label, all_calls))
    primary = features(counts(g, pairs, label, all_calls))[0]
    sims = score(g, primary, g.relabel(rng, DRAWS))
    report["p"] = float((1 + np.sum(sims >= report["voice"]["rank"][0] - 1e-12)) / (1 + DRAWS))
    return report, sims


def main():
    data = read()
    _, groups = load()
    rng = np.random.default_rng(343)
    report, null = {}, np.zeros(DRAWS)
    run = Run("0343 predict voices on unseen days", ["fits"])
    with run.stage("fits") as stage:
        for year in (2020, 2022):
            row, sims = analyze(data, groups[year], year, rng, stage)
            report[str(year)] = row
            null += sims * len(groups[year].partners) / 16
    pooled = {
        k: (3 * report["2020"][k]["rank"][0] + report["2022"][k]["rank"][0]) / 4
        for k in report["2020"]
        if isinstance(report["2020"][k], dict)
    }
    p = (1 + int(np.sum(null >= pooled["voice"] - 1e-12))) / (1 + DRAWS)
    passed = (
        pooled["voice"] > 0.65
        and all(row["voice"]["rank"][0] > 0.5 for row in report.values())
        and p < 0.05
    )
    report["pooled"] = {"first_second": pooled, "draws": DRAWS, "p": p, "passed": passed}
    print(report["pooled"])
    (HERE / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
