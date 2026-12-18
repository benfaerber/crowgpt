from encounters import HERE, calendar, interval, np, permutation, read, sampled, summarize, transfer  # isort: skip

import json


def test_rule(d, a, b, include, x, w, rng):
    q = summarize(d, a, b, include, x)
    null = permutation(d, a, b, include, x, rng)
    p = float((1 + (null >= q["score"] - 1e-12).sum()) / (len(null) + 1))
    scores, complete = sampled(d, a, b, include, x, w)
    return {**q, **interval(scores, complete), "p": p}, scores


def study(d):
    rng = np.random.default_rng(378)
    count = d["count"]
    dur = d["duration"]
    active = d["clear"] > 0
    all_ = count >= 0
    family = np.isin(d["party"], ["pair(s)", "family(ies)"])
    w = calendar(d, rng)
    out = {"coverage": {}}
    for k in sorted(set(d["class"])):
        use = d["class"] == k
        out["coverage"][str(k)] = {
            "all": int(use.sum()),
            "any": int((count[use] > 0).sum()),
            "clear": int(active[use].sum()),
        }
    level, _ = test_rule(d, "hawk", "comparison", all_, count, w, rng)
    length, model = test_rule(d, "ground", "hawk", active, dur, w, rng)
    small, big = sorted([level, length], key=lambda r: r["p"])
    small["holm"] = min(1.0, 2 * small["p"])
    big["holm"] = max(small["holm"], big["p"])
    for q in (level, length):
        q["pass"] = bool(
            q["score"] >= 0.7
            and min(q["years"].values()) > 0.5
            and q["ci"][0] > 0.5
            and q["holm"] <= 0.05
        )
    out["hawk_vs_comparison"] = level
    out["length"] = length
    control, same = sampled(d, "ground", "hawk", active, count, w)
    compare = summarize(d, "ground", "hawk", active, count)
    out["duration_gain"] = {
        "difference": length["score"] - compare["score"],
        **interval(model - control, same),
    }
    checks = {
        "exclude_ground_pigeon": summarize(
            d, "hawk", "comparison", d["treatment"] != "pigeon(ground)", count
        ),
        "elevated_first_year": summarize(
            d, "hawk", "comparison", (d["treatment"] != "pigeon(ground)") & (d["year"] == "2021"), count
        ),
        "ground_vs_comparison": summarize(d, "ground", "comparison", all_, count),
        "family_ground": summarize(d, "ground", "comparison", family, count),
        "family_hawk": summarize(d, "hawk", "comparison", family, count),
        "ground_vs_hawk": summarize(d, "ground", "hawk", all_, count),
        "count_when_clear": compare,
        "two_clear": summarize(d, "ground", "hawk", d["clear"] >= 2, dur),
        "similar_count": summarize(
            d,
            "ground",
            "hawk",
            active,
            dur,
            lambda i, j: np.maximum(count[i], count[j]) <= 2 * np.minimum(count[i], count[j]),
        ),
        "no_more": summarize(d, "ground", "hawk", active, dur, lambda i, j: count[i] <= count[j]),
    }
    for label, inputs in [("count", [np.log1p(count)]), ("both", [np.log1p(count), np.log(dur)])]:
        predicted = transfer(d, active, inputs)
        checks["transfer_" + label] = summarize(d, "ground", "hawk", active, predicted)
    out["checks"] = checks
    return out


if __name__ == "__main__":
    result = study(read())
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for k, r in result.items():
        if k == "checks":
            for a, b in r.items():
                print(a, b["contrasts"], b.get("trials"), b.get("years"), b.get("score"))
        else:
            print(k, {field: v for field, v in r.items() if field != "cells"})
