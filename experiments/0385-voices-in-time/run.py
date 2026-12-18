"""Evaluate the frozen voice tracks and the previous listener on common references."""

from scenes import HERE, METHODS, YEARS  # isort: skip

import json

import metrics as m
import moments as ev
import numpy as np
from crowgpt.progress import Run
from rooks import load
from twotimes import args


def colony(batch, year, g, files, length, rng, update):
    stems = sorted(s for s in batch.stems if s.startswith(str(year)))
    days = sorted({s[:8] for s in stems})
    dt = np.array([sum(length[s] for s in stems if s[:8] == d) for d in days], dtype=np.int64)
    n = len(dt)
    boot = rng.multinomial(n, np.full(n, 1 / n), m.NBOOT)
    budget = np.ceil(5 * (boot @ dt) / m.HOUR).astype(int)
    ref = {s: ev.actual(g, files[s]) for s in stems}
    previous = ev.baseline(batch, year)
    out = {
        "hours": float(dt.sum() / m.HOUR),
        "dates": n,
        "individual": sum(r.kind == "separate" for a, b in ref.values() for r in a),
        "changes": sum(r.kind == "separate" for a, b in ref.values() for r in b),
        "groups": sum(r.kind == "overlap" for a, b in ref.values() for r in b),
    }
    hits = {}
    for j, method in enumerate(("previous", *METHODS)):
        outcome = [{}, {}]
        for i, s in enumerate(stems):
            p = previous[s] if method == "previous" else ev.predict(ev.read_track(batch, method, s))
            for k in range(2):
                outcome[k][s] = ev.audit(p[k], ref[s][k], g)
            update(j * len(stems) + i + 1, 3 * len(stems), method)
        report = {}
        for k, key in enumerate(["voice", "pair"]):
            z = m.combine(outcome[k], days)
            total = sum(len(ref[s][k]) for s in stems)
            summary = m.summary(z, total, dt.sum())
            if k == 1:
                summary["days"] = m.by_date(z, dt)
                hits[method] = m.redraw(z, boot, budget)
                summary["ci"] = m.ci(hits[method] / budget)
                summary["change_ci"] = m.ci((hits[method] - hits["previous"]) / budget)
            report[key] = summary
        out[method] = report
        print(
            year,
            method,
            "names AP",
            round(report["voice"]["ap"], 4),
            "pair AP",
            round(report["pair"]["ap"], 4),
            report["pair"]["rate"]["5"],
            flush=True,
        )
    return out, (budget, hits)


def main():
    batch = args()
    rng = np.random.default_rng(385)
    files, groups = load()
    length = batch.lengths()
    run = Run("0385 Locate two callers " + batch.dest.name, ["A", "B"])
    result = {}
    draws = []
    for y, key in zip(YEARS, ["A", "B"], strict=True):
        with run.stage(key) as stage:
            result[key], d = colony(batch, y, groups[y], files[y], length, rng, stage.update)
            draws.append(d)
    result["pooled"] = m.pool(result, draws)
    print("pooled", result["pooled"])
    target = HERE / ("results.json" if batch.dev else "additional.json")
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
