"""Compare clocks with both constrained swaps and held-out log scores."""

from swaps import HERE, exchanges, tests  # isort: skip

import json

import numpy as np
from clocks import predict, simulated, summary
from crowgpt.progress import Run
from rooks import load


def prefer(ranks, predictions):
    start = ranks["start"]["adjusted"] <= 0.05
    finish = ranks["finish"]["adjusted"] <= 0.05
    g = [predictions[k]["gain"][-1] for k in ("2020", "2022")]
    pool = predictions["pooled"]
    val = pool["gain"][-1]
    low, high = pool["interval"][-1]
    if start and not finish and val >= 0.02 and low > 0 and min(g) > 0:
        return "finish"
    if finish and not start and val <= -0.02 and high < 0 and max(g) < 0:
        return "start"
    return "neither"


def main():
    files, groups = load()
    rng = np.random.default_rng(367)
    run = Run("0367 Start or finish clocks", ["simulation", "swaps", "forecast", "controls"])
    result = {"simulation": {}}
    with run.stage("simulation") as stage:
        for i, k in enumerate(("start", "finish", "uniform")):
            rows = simulated(rng, k)
            result["simulation"][k] = {
                "ranks": tests(rows, 50000, rng, 999),
                "model": summary(rows, predict(rows), rng),
            }
            stage.update(i + 1, 3)
    rows = exchanges(files, groups)
    with run.stage("swaps") as stage:
        result["ranks"] = tests(rows, 50000, rng)
        stage.update(1, 1)
    with run.stage("forecast") as stage:
        forecast = predict(rows)
        report = {
            "pooled": summary(rows, forecast, rng),
            "transfer": summary(rows, predict(rows, other=True), rng),
        }
        for year in ("2020", "2022"):
            ids = np.array([r.date.startswith(year) for r in rows])
            subset = [r for r, use in zip(rows, ids) if use]
            report[year] = summary(subset, forecast[ids], rng)
        result["model"] = report
        result["prefer"] = prefer(result["ranks"], report)
        print("Primary", result["ranks"], report["pooled"], result["prefer"])
        stage.update(1, 1)
    with run.stage("controls") as stage:
        checks = {
            "2020": ([r for r in rows if r.date[:4] == "2020"], 50000),
            "2022": ([r for r in rows if r.date[:4] == "2022"], 50000),
            "2021": (exchanges(files, groups, years=(2021,)), 50000),
            "mate": ([r for r in rows if r.mate], 50000),
            "nonmate": ([r for r in rows if not r.mate], 50000),
            "repeat": (exchanges(files, groups, repeats=True), 50000),
            "reverse": (exchanges(files, groups, reverse=True), 50000),
            "zero": (exchanges(files, groups, guard=0), 0),
            "long": (exchanges(files, groups, guard=100000), 100000),
        }
        result["controls"] = {}
        for i, (key, (data, guard)) in enumerate(checks.items()):
            r = {"ranks": tests(data, guard, rng, 0), "model": summary(data, predict(data, guard), rng)}
            result["controls"][key] = r
            stage.update(i + 1, len(checks))
            print(
                key,
                len(data),
                r["ranks"]["start"]["rank"],
                r["ranks"]["finish"]["rank"],
                r["model"]["gain"][-1],
            )
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
