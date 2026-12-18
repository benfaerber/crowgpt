"""Use every selected comparison under crossed dates and callers."""

from voices import FEATURES, HERE, OUT, w  # isort: skip

import json

import numpy as np
import recipient_model as model
from crowgpt.progress import Run

REPS = {"reverse": 9999, "shuffle": 1999, "week": 2000}


def brief(v):
    return {k: v[k] for k in ("n", "dates", "mean", "positive", "pooled", "equal")}


def analyze(t, parts, a, all_rows):
    ref = json.loads((w.HERE / "results.json").read_text())["17"]
    x = a["primary"]
    d = w.difference(t, x)
    main = model.decisions(t, parts, d)[0]
    scores = w.scores(t, main)
    results = {
        "primary": scores,
        "duration": ref["duration"],
        "clipped_max": float(a["clipped"].max()),
        "background_files": int(np.isfinite(a["before"][:, 0]).sum()),
    }
    time = w.difference(t, w.measurements(t))
    dur = w.duration(t, parts, time)[0]
    assert abs(w.scores(t, dur)["mean"] - ref["duration"]["mean"]) < 1e-12
    prev = 0.5 + 0.5 * w.prevalence(t, parts, all_rows, 17) * w.sign(time)
    assert abs(w.scores(t, prev)["mean"] - ref["prevalence"]["mean"]) < 1e-12
    np.testing.assert_array_equal(np.isfinite(main), np.isfinite(dur))
    np.savez_compressed(
        OUT / "wins.npz", number=a["number"], x=t["x"], y=t["y"], main=main, dur=dur, prev=prev
    )
    combined = np.column_stack([a["timing"], a["level"]])
    residual = model.on_residual(t, parts, d, w.difference(t, combined))
    results.update(
        {
            "prevalence": brief(w.scores(t, prev)),
            "residual": brief(w.scores(t, residual)),
            "timing_level": brief(model.summarize(t, combined, parts)),
            "earlier": brief(model.summarize(t, x, w.folds(t, earlier=True))),
            "gap5": brief(model.summarize(t, x, w.folds(t, t["gap"] >= 5))),
        }
    )
    for key in ("timing", "level", "early40", "early100"):
        results[key] = brief(model.summarize(t, a[key], parts))
    included = np.isfinite(w.difference(t, a["before"])).all(1)
    bg = w.folds(t, included)
    results["background"] = brief(model.summarize(t, a["before"], bg))
    results["same_retrained"] = brief(model.summarize(t, x, bg))
    results["same_unmodified"] = brief(
        w.scores(t, np.where(w.weight_matrix(t, bg).any(1), main, np.nan))
    )
    return main, results


def main():
    run = Run("0381 Predict listener in new group", ["sample", "scores", *REPS])
    rng = np.random.default_rng(381)
    with run.stage("sample") as stage:
        rows = w.eligible()
        t = w.setup(w.select(rows, 17))
        parts = w.folds(t)
        with np.load(FEATURES, allow_pickle=False) as z:
            a = dict(z)
        np.testing.assert_array_equal(a["number"], [v.number for v in t["files"]])
        stage.update(1, 1)
    with run.stage("scores") as stage:
        primary, result = analyze(t, parts, a, rows)
        estimate = result["primary"]["mean"]
        print("primary", estimate, "across", result["primary"]["n"], flush=True)
        stage.update(1, 1)
    res = {}
    for task, n in REPS.items():
        with run.stage(task) as stage:
            row = model.draws(t, parts, a["primary"], primary, estimate, task, rng, n, stage.update)
            print(task, row, flush=True)
            res[task] = row
    result["resampling"] = res
    result["passes"] = bool(
        estimate >= 0.55
        and result["primary"]["positive"] >= 6
        and max(res["reverse"]["p"], res["shuffle"]["p"]) <= 0.05
        and min(res["week"]["ci"][0] - 0.5, res["week"]["difference"]["ci"][0]) > 0
    )
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
