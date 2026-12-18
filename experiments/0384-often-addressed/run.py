import json

import frequency as f
import numpy as np
from crowgpt.progress import Run


def brief(d):
    return {k: v for k, v in d.items() if k not in ("omit", "by_pair", "by_caller")}


def checks(t, events, prior, n):
    rows = t["rows"]
    mask = lambda fn: np.array([fn(m) for m in rows])
    summary = {}

    def add(key, sel):
        summary[key] = brief(f.predict(t, n, keep=sel))

    for context in sorted({r.x.context for r in rows}):
        add("context_" + str(context), mask(lambda r, c=context: r.x.context == c))
    for treatment in (9, 10):
        add("treatment_" + str(treatment), mask(lambda r, tr=treatment: r.x.treatment == tr))
    add("small", n.sum(1) < 20)
    add("medium", (n.sum(1) >= 20) & (n.sum(1) < 100))
    add("large", n.sum(1) >= 100)
    add("gap5", t["gap"] >= 5)
    add("max300", t["gap"] <= 300)
    add("without_218_233", mask(lambda r: not {218, 233} & set(r.pair)))
    add("known_same_sex", mask(lambda r: f.sex(r.x.receiver) == f.sex(r.y.receiver) in ("M", "F")))
    earlier = f.tallies(t, events, forward=True)[0].sum(0)
    summary["earlier"] = brief(f.predict(t, earlier, keep=earlier.sum(1) > 0))
    omit = f.tallies(t, [r for r in events if r.number not in prior])[0].sum(0)
    summary["unused"] = brief(
        f.predict(t, omit, keep=mask(lambda r: r.x.number not in prior and r.y.number not in prior))
    )
    for k in ("first", "clock"):
        summary[k] = brief(f.predict(t, n, k))
    return summary


def main():
    run = Run("0384 Earlier groups", ["sample", "score", "resample"])
    with run.stage("sample") as stage:
        events, prior, t = f.inputs()
        counts, index = f.tallies(t, events)
        n = counts.sum(0)
        stage.update(1, 1)
    with run.stage("score") as stage:
        main = f.predict(t, n)
        check = checks(t, events, prior, n)
        stage.update(1, 1)
    with run.stage("resample") as stage:
        ci = f.resample(t, counts, index, main["mean"], np.random.default_rng(384), stage.update)
    result = {
        "eligible": len(events),
        "files": len(t["files"]),
        "weeks": len(counts),
        "selected_weeks": len(t["weeks"]),
        "pairs": len(t["pairs"]),
        "primary": main,
        "checks": check,
        "resampling": ci,
        "passes": main["mean"] >= 0.55
        and ci["week"]["ci"][0] > 0.5
        and max(ci[k]["p"] for k in ["reverse", "shuffle"]) <= 0.05,
    }
    (f.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(brief(main), ci)
    print({k: (d["n"], round(d["mean"], 4) if d["n"] else None) for k, d in check.items()})


if __name__ == "__main__":
    main()
