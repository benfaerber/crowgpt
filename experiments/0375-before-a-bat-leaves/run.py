"""Report all fixed windows, secondary controls and repeated-fit null tests."""

from interactions import HERE, OUT, frame, sample  # isort: skip

import json

import numpy as np
from bat_nulls import Evaluation, ci, fixed_days, pvalue, simulate
from crowgpt.progress import Run
from matched import brief, group_scores, predict
from measure import DATA_FILE

REPS = {"sign": 9999, "shuffle": 1999, "refit": 2000}


def modes(array):
    return {
        k: array[k]
        for k in ("primary", "timing", "level", "before", "early40", "early100", "first500", "last250")
    } | {
        "timing_level": np.column_stack((array["timing"], array["level"])),
    }


def subgroups(d, p):
    summaries = {}
    for k in ("block", "receiver", "caller"):
        table = {}
        for value in np.unique(d[k]):
            here = d[k][d["group"]] == value
            table[int(value)] = brief(d, p, here)
            if k == "receiver":
                table[int(value)]["mean_without"] = brief(d, p, ~here)["mean"]
        summaries[k] = table
    return summaries


def details(d, features, rng, progress):
    n = len(np.unique(d["day"]))
    bootstrap = rng.multinomial(n, np.ones(n) / n, size=20000)
    model = modes(features)
    results = {
        "windows": {},
        "comparison": {},
        "subsets": {},
        "trial_checks": {
            "clipping_max": float(features["clipped"].max()),
            "clipping_ge_1pct": int((features["clipped"] >= 0.01).sum()),
        },
    }
    curves = {}
    predictions = {}
    main = []
    for j, (key, x) in enumerate(model.items()):
        p, folds = predict(d, x)
        predictions[key] = p
        if key == "primary":
            main = folds
            assert np.isfinite(p).all()
        results["windows"][key] = brief(d, p)
        values = group_scores(d, p)
        curves[key] = values
        info = results["windows"][key]
        info.update(
            folds=len(folds),
            smallest_train=min(len(z.train) for z in folds),
            largest_train=max(len(z.train) for z in folds),
            ci=ci(fixed_days(d["day"], values, bootstrap)),
        )
        progress(j + 1, len(model) + 1)
    p = predictions["primary"]
    for name in [
        "timing",
        "level",
        "timing_level",
        "before",
        "first500",
        "early40",
        "early100",
        "last250",
    ]:
        scores = predictions[name]
        valid = np.isfinite(scores)
        same = group_scores(d, p, valid)
        difference = same - curves[name]
        results["comparison"][name] = {
            "primary_on_common": float(np.nanmean(same)),
            "advantage": float(np.nanmean(difference)),
            "ci": ci(fixed_days(d["day"], difference, bootstrap)),
        }
    for name, mask in {
        "caller_stay": d["caller_stay"],
        "later_voice": d["later_voice"],
        "extra250": np.isfinite(features["first500"][:, 0]),
        "flight_vs_stay": d["outcome"] != 4,
        "crawl_vs_stay": d["outcome"] != 2,
    }.items():
        results["subsets"][name] = brief(d, p, mask)
    results["strata"] = subgroups(d, p)
    for name, x in model.items():
        if name not in ("primary", "timing", "before", "timing_level"):
            continue
        forward, _training = predict(d, x, forward=True)
        results.setdefault("forward", {})[name] = brief(d, forward)
    progress(len(model) + 1, len(model) + 1)
    np.savez_compressed(OUT / "scores.npz", number=d["number"], **predictions)
    return results, main


def evaluate():
    run = Run("0375 Predict receiver actions", ["data", "scores", *REPS])
    rng = np.random.default_rng(375)
    with run.stage("data") as stage:
        d = frame(sample())
        with np.load(DATA_FILE, allow_pickle=False) as z:
            data = dict(z)
        np.testing.assert_array_equal(data["number"], d["number"])
        stage.update(1, 1)
    with run.stage("scores") as stage:
        results, folds = details(d, data, rng, stage.update)
        ev = Evaluation(d, data["primary"], folds)
        observed = results["windows"]["primary"]["mean"]
        np.testing.assert_allclose(ev.sign_change(np.ones((1, ev.days))), observed)
        np.testing.assert_allclose(ev.within(d["leave"][None, :]), observed)
        np.testing.assert_allclose(ev.resample(np.ones((1, ev.days))), observed)
        print(results["windows"], flush=True)
    values = {}
    for k, n in REPS.items():
        with run.stage(k) as stage:
            draws = simulate(ev, k, n, rng, stage.update)
            values[k] = draws
            assert len(draws) == n and ((0 <= draws) & (draws <= 1)).all()
            row = {"mean": float(draws.mean()), "ci": ci(draws), "n": n}
            if k != "refit":
                row["p"] = pvalue(draws, observed)
            results[k] = row
            print(k, row, flush=True)
    np.savez_compressed(OUT / "resampling.npz", **values)
    results["checks"] = {
        "above_target": observed >= 0.6,
        "date_interval": results["windows"]["primary"]["ci"][0] > 0.5,
        "refit_interval": results["refit"]["ci"][0] > 0.5,
        "sign": results["sign"]["p"] <= 0.05,
        "shuffle": results["shuffle"]["p"] <= 0.05,
        "beat_timing": results["comparison"]["timing"]["ci"][0] > 0,
        "frequent_recipients": all(results["strata"]["receiver"][k]["mean"] > 0.5 for k in (218, 233)),
    }
    results["passes"] = all(results["checks"].values())
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(results["checks"])


if __name__ == "__main__":
    evaluate()
