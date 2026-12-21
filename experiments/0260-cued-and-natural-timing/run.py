"""Does a slowing in the gaps reappear in a second set?"""

import json

import numpy as np
from durations import (
    HERE,
    OUT,
    by,
    cohort,
    describe,
    pairset,
    save,
    sequences,
    study,
    widths,
)


def audit(v):
    g = np.concatenate([r["gap"] for r in v])
    used = cohort(v)
    stamp = [
        {"time": (r["date"], round(t * 1e3)), "file": r["file"]}
        for r in v
        for t in r["on"]
    ]
    return {
        "total": len(v),
        "repeated_ms_across_files": sum(
            len(by(a, "file")) > 1 for a in by(stamp, "time").values()
        ),
        "negative_gaps": sum(g < -0.005 - 1e-8),
        "over_second": sum(g > 1.00000001),
        "within": len(used),
        "min_gap": np.min(g),
        "max_gap": np.max(g),
        "blocks_mixed_day_or_collection": sum(
            len(by(x, "date", "group")) > 1 for x in by(v, "bird").values()
        ),
        "repeated_full_duration_patterns_three": sum(
            len(a) - 1
            for a in by(
                [
                    r | {"pattern": tuple(np.rint(r["duration"] * 1000).astype("i"))}
                    for r in v
                    if r["n"] >= 3
                ],
                "pattern",
            ).values()
        ),
    }


def main():
    h = sequences()
    lab = sequences("lab")
    g = study(cohort(h))
    a = describe(g, test=True)
    a["passes"] = a["units"] >= 30 and a["slow"]["mean"] > 0 and a["slow"]["p"] < 0.05
    print(a["units"], a["sequences"], a["slow"], a["gap"], a["duration"], flush=True)
    out = {
        "input": json.loads((OUT / "checks.json").read_text()),
        "primary": a,
        "checks": {"on": audit(h)},
        "all": describe(study(h)),
        "four_plus": describe([r for r in g if r["n"] >= 4]),
        "tight": describe(study(cohort(h, 0.75))),
        "onset_limit": describe([r for r in g if max(r["ioi"]) <= 1.0000001]),
        "date": describe(g, keys=("date", "bird", "file")),
        "restart": pairset(cohort(h), m=3),
        "widths": {"lab": widths(lab, True), "wild": widths(h)},
        "collections": {k: describe(z) for k, z in by(g, "group").items()},
        "lengths": {k: describe(z, brief=True) for k, z in by(g, "n").items()},
    }
    for mode in ["off", "mid"]:
        z = sequences("wild", mode)
        out["checks"][mode] = audit(z)
        out[mode] = describe(study(cohort(z)))
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
