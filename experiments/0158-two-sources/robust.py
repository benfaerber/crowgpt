"""Follow-up contrasts for switched streams and the earlier pause result."""

import json
from collections import Counter, defaultdict

import numpy as np
from archive import HERE, OUT, interval


def covariates(r):
    return np.array(
        [
            r["values"][2],
            r["values"][1],
            r["level"],
            (r["time"] - r["start"]) * 5,
            min(8, r["ordinal"]),
        ]
    )


def match(rows, mode):
    files = defaultdict(lambda: [[], []])
    for r in rows:
        if "source" not in r:
            continue
        if mode == "crow" and r.get("ac", 0) < 0.8:
            continue
        files[r["who"], r["rid"]][int(r["source"] == "switch")].append(r)
    people = defaultdict(list)
    limits = np.array([3, 120, 6, 120, 2])
    for (who, rid), (a, b) in files.items():
        if not a or not b:
            continue
        if mode != "all":
            options = []
            for x in a:
                for y in b:
                    if min(x["time"], y["time"]) + 14 > max(x["start"], y["start"]):
                        continue
                    d = abs(covariates(x) - covariates(y)) / limits
                    if mode == "caliper" and max(d) > 1:
                        continue
                    options.append((d @ d, x, y))
            if not options:
                continue
            _, x, y = min(options, key=lambda s: s[0])
            a, b = [x], [y]

        def avg(g):
            return np.mean([np.r_[r["values"][0], covariates(r)] for r in g], axis=0)

        people[who].append([avg(a), avg(b)])
    if not people:
        return {"people": 0}
    lo, hi = np.array([np.mean(v, axis=0) for v in people.values()]).transpose(1, 0, 2)
    d = hi[:, 0] - lo[:, 0]
    return {
        "files": sum(map(len, people.values())),
        "people": len(d),
        "higher": int(sum(d > 0)),
        "median": float(np.median(d)),
        "stable": lo.mean(0).tolist(),
        "switch": hi.mean(0).tolist(),
        "delta": interval(d),
    }


def pause(rows):
    edges = json.loads((HERE.parent / "0154-hearing-a-pause/novelty.json").read_text())[
        "quartiles"
    ]
    who = Counter(r["who"] for r in rows)
    groups = defaultdict(lambda: [[], []])
    sums = np.zeros((4, 2))
    for r in rows:
        q = np.searchsorted(edges, r["latest"], side="right")
        sums[q] += np.array([r["quiet"], 1]) / who[r["who"]]
        if q in (0, 3):
            groups[r["who"], r["rid"]][int(q == 3)].append(r["quiet"])
    diffs = defaultdict(list)
    for (person, rid), (a, b) in groups.items():
        if a and b:
            diffs[person].append(np.mean(b) - np.mean(a))
    return {
        "n": len(rows),
        "people": len(who),
        "rates": (sums[:, 0] / sums[:, 1]).tolist(),
        "paired_people": len(diffs),
        "high_minus_low": interval([np.mean(v) for v in diffs.values()]),
    }


if __name__ == "__main__":
    rows = json.loads((OUT / "observations.json").read_text())
    out = {key: match(rows, key) for key in ["all", "nearest", "caliper", "crow"]}
    test = [r for r in rows if r["split"] == "test" and "current" in r]
    for key, sub in [
        ("covered", test),
        ("strong", [r for r in test if r["ac"] >= 0.8]),
        ("strong_low", [r for r in test if r["ac"] >= 0.8 and r["current"] < 0.583]),
        ("strong_other", [r for r in test if r["ac"] >= 0.8 and r["other"] < 0.1]),
        ("low", [r for r in test if r["current"] < 0.583]),
        ("crowded", [r for r in test if r["current"] >= 0.924]),
        (
            "strict",
            [
                r
                for r in test
                if r["current"] < 0.583 and r["ac"] >= 0.8 and r["other"] < 0.1
            ],
        ),
    ]:
        out[key] = pause(sub)
    (HERE / "robust.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    for k, r in out.items():
        print(k, r)
