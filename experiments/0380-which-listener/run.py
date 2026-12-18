"""One contrast per recipient pair, caller and day. No audio needed."""

import json
from collections import defaultdict

import listeners as work
import numpy as np
from crowgpt.progress import Run


def resampling(t, parts, rng, update):
    x = work.measurements(t)
    matrix = work.weight_matrix(t, parts)
    diff = work.difference(t, x)
    baseline = work.scores(t, work.duration(t, parts, diff)[0])["mean"]
    out = {}
    done = 0
    for task in ("day", "week", "reverse", "shuffle"):
        reps = 10000 if task in ("day", "week") else 9999
        values = []
        unsupported = 0
        for start in range(0, reps, 500):
            n = min(500, reps - start)
            if task in ("day", "week"):
                total = len(np.unique(t[task]))
                w = rng.multinomial(total, np.ones(total) / total, size=n)[:, t[task]]
                v = work.duration(t, parts, diff, w)
            else:
                w = np.ones((n, len(diff)))
                if task == "reverse":
                    contrast = diff * rng.choice([-1, 1], (n, len(t["days"])))[:, t["day"]]
                else:
                    z = x[work.reassigned(t, rng, n)]
                    contrast = z[:, t["x"]] - z[:, t["y"]]
                v = work.duration(t, parts, contrast)
            y, missing = work.weighted(v, w, matrix)
            values.extend(y)
            unsupported += int(missing.sum())
            done += n
            update(done, 39998, task)
        a = np.array(values)
        assert len(a) == reps and np.isfinite(a).all()
        out[task] = {
            "reps": reps,
            "missing_pair": unsupported,
            "mean": float(a.mean()),
            "ci": np.quantile(a, [0.025, 0.975]).tolist(),
        }
        if task in ("reverse", "shuffle"):
            out[task]["p"] = float((1 + (a >= baseline - 1e-12).sum()) / (reps + 1))
    return out


def analysis(t, all_rows, panel, parts):
    def score(fs=parts, which="duration"):
        d = work.difference(t, work.measurements(t, which))
        return work.scores(t, work.duration(t, fs, d)[0])

    def brief(v):
        return {k: v[k] for k in ("n", "dates", "mean", "positive", "pooled", "equal")}

    d = work.difference(t, work.measurements(t))
    main = score()
    result = {
        "selection": {
            "comparisons": len(d),
            "files": len(t["files"]),
            "dates": len(t["days"]),
            "weeks": len(t["weeks"]),
            "gap_median": float(np.median(t["gap"])),
            "fits": len(parts),
            "training_min": min(len(f.tr) for f in parts),
            "training_max": max(len(f.tr) for f in parts),
        },
        "duration": main,
        "clock": brief(score(which="clock")),
        "first": brief(score(which="first")),
        "earlier": brief(score(work.folds(t, earlier=True))),
        "gap5": brief(score(work.folds(t, t["gap"] >= 5))),
        "max300": brief(score(work.folds(t, t["gap"] <= 300))),
    }
    direction = np.full(len(d), np.nan)
    for f in parts:
        direction[f.te] = np.sign(d[f.tr].sum())
    freq = work.prevalence(t, parts, all_rows, panel)
    prior = 0.5 + 0.5 * freq * work.sign(d)
    result["prevalence"] = brief(work.scores(t, prior))
    different = direction * freq < 0
    if different.any():
        result["disagree"] = brief(work.scores(t, np.where(different, 1 - prior, np.nan)))
    if panel == 16:
        y = work.duration(t, parts, d)[0]
        ix = t["pairs"].index((208, 221))
        result["exclude_old"] = brief(work.scores(t, np.where(t["pair"] == ix, np.nan, y)))
    return result


def after(all_rows, tables):
    # Same recipients, new caller after groups were mixed.
    rules = {}
    for panel, t in tables.items():
        d = work.difference(t, work.measurements(t))
        for j, pair in enumerate(t["pairs"]):
            s = d[t["pair"] == j]
            if len(s) >= 5:
                rules[pair] = (panel, np.sign(s.sum()))
    match = [
        m
        for k in (18, 19, 20)
        for m in work.select(all_rows, k)
        if m.pair in rules and m.who not in work.PANELS[rules[m.pair][0]]
    ]
    t = work.setup(match)
    d = work.difference(t, work.measurements(t))
    y = 0.5 + 0.5 * work.sign(d) * np.array([rules[m.pair][1] for m in match])
    summary = work.scores(t, y)
    by = defaultdict(list)
    for m, v in zip(match, y, strict=True):
        by[str(rules[m.pair][0])].append(v)
    summary["by_source_group"] = {k: {"n": len(v), "pooled": float(np.mean(v))} for k, v in by.items()}
    return summary


def main():
    run = Run("0380 Listener duration", ["select", "predict", "resample"])
    with run.stage("select") as stage:
        data = work.eligible()
        t = {k: work.setup(work.select(data, k)) for k in (17, 16)}
        assert (len(t[17]["rows"]), len(t[17]["files"])) == (555, 960)
        assert not work.PANELS[16] & work.PANELS[17]
        stage.update(1, 1)
    with run.stage("predict") as stage:
        p = {k: work.folds(v) for k, v in t.items()}
        result = {str(k): analysis(v, data, k, p[k]) for k, v in t.items()}
        result["new_callers"] = after(data, t)
        stage.update(1, 1)
    with run.stage("resample") as stage:
        r = resampling(t[17], p[17], np.random.default_rng(380), stage.update)
    result["resampling"] = r
    a = result["17"]["duration"]
    result["passes"] = (
        a["mean"] >= 0.55
        and a["positive"] >= 6
        and r["week"]["ci"][0] > 0.5
        and max(r["reverse"]["p"], r["shuffle"]["p"]) <= 0.05
    )
    (work.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["17"]["selection"], result["passes"], r)
    for k in ["17", "16"]:
        print(k, {i: (d["n"], round(d["mean"], 4)) for i, d in result[k].items() if "mean" in d})
    print("later", result["new_callers"]["by_source_group"])


if __name__ == "__main__":
    main()
