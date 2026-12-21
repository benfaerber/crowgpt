"""How much passage of time does knowing the total count explain?"""

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0173-shared-tempo"))
from rhythm import aggregate, all_files, intervals, pulses, runs, save, weights


def fit(rows):
    y = [intervals(x) for f, x in rows]
    steps = np.array([len(d) - 1 for d in y])
    change = np.array([d[-1] - d[0] for d in y])
    w = weights(rows)

    def offset(p):
        scale = (steps / 3) ** p
        idx = np.argsort(change / scale)
        v = (w * scale)[idx]
        return (change / scale)[idx[np.searchsorted(v.cumsum(), v.sum() * 0.5)]]

    def loss(p):
        return w @ abs(change - offset(p) * (steps / 3) ** p)

    p = minimize_scalar(loss, method="bounded", bounds=(-1, 2)).x
    return {
        tag: [float(power), float(offset(power))]
        for tag, power in [("flat", 0), ("linear", 1), ("learned", p)]
    }


def stats(rows, models, clock="a"):
    if not rows:
        return {}
    y = [intervals(x, clock) for f, x in rows]
    steps = np.array([len(d) - 1 for d in y])
    change = np.array([d[-1] - d[0] for d in y])
    error = {k: abs(change - h * (steps / 3) ** p) for k, (p, h) in models.items()}
    return aggregate(
        rows,
        dict(
            first=[d[0] for d in y],
            last=[d[-1] for d in y],
            change=change,
            ratio=[d[-1] / d.mean() - d[0] / d.mean() for d in y],
            step=change / steps,
            early=[d[2] - d[0] for d in y],
            late=[d[-1] - d[-3] for d in y],
            constant_gain=error["linear"] - error["flat"],
            learned_gain=error["linear"] - error["learned"],
            over_constant=error["flat"] - error["learned"],
            **error,
        ),
    )


def paired(files, clock="a", clean=False, mindiff=1, people=5):
    pairs = []
    for f in files:
        for x, y in combinations(
            [z for z in f["series"] if 4 <= z["n"] <= 10 and (not clean or z["clean"])],
            2,
        ):
            if abs(x["n"] - y["n"]) < mindiff:
                continue
            if x["n"] > y["n"]:
                x, y = y, x
            a, b = intervals(x, clock), intervals(y, clock)

            def vec(d):
                delta = d[-1] - d[0]
                return np.array(
                    [
                        d[0],
                        d[-1],
                        delta,
                        delta / (len(d) - 1),
                        d[2] - d[0],
                        d[-1] - d[-3],
                        delta / d.mean(),
                    ]
                )

            pairs.append((f, vec(b) - vec(a)))
    keep = {
        s
        for s in {f["species"] for f, _ in pairs}
        if len({f["who"] for f, _ in pairs if f["species"] == s}) >= people
    }
    pairs = [(f, v) for f, v in pairs if f["species"] in keep]
    if not pairs:
        return {}
    return aggregate(
        pairs,
        dict(
            zip(
                ["first", "last", "change", "step", "early", "late", "ratio"],
                np.stack([d for f, d in pairs]).T,
            )
        ),
    )


def main():
    groups = all_files()
    models = fit(runs(groups["train"], 4, 10))
    print(models)
    out = {"models": models}
    for k in [
        "train",
        "test",
        "raven",
        "beyond",
        "pulse_test",
        "pulse_raven",
        "video",
        "recovered",
    ]:
        files = groups[k] if k in groups else list(pulses(k[6:]))
        rows = runs(files, 4, 10, people=5)
        a = stats(rows, models)
        if not a:
            continue
        entry = {
            "all": a,
            "by_count": {
                str(n): stats([(f, x) for f, x in rows if x["n"] == n], models)
                for n in range(4, 11)
            },
        }
        for name, options in [
            ("pairs", {}),
            ("diff2", {"mindiff": 2}),
            ("clean", {"clean": True}),
            ("mid", {"clock": "mid"}),
        ]:
            if name == "mid" and "pulse" in k:
                continue
            entry[name] = paired(files, **options)
        out[k] = entry
        print(
            k,
            a["n"],
            np.round(a["estimates"]["constant_gain"], 1),
            np.round(a["estimates"]["over_constant"], 1),
        )
        if k in ["test", "train", "raven", "pulse_test", "beyond"]:
            print(
                "total",
                [
                    round(r["estimates"]["change"][0])
                    for r in entry["by_count"].values()
                    if r
                ],
            )
            p = entry["pairs"]
            print(
                p["n"],
                p["contributors"],
                {
                    key: np.round(p["estimates"][key], 1).tolist()
                    for key in ["first", "change", "step", "early"]
                },
            )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
