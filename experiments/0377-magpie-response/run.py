import json

from replies import (
    HERE,
    TIMES,
    bootstrap,
    effect,
    gained,
    load,
    np,
    projection,
    randomize,
    refit,
    report,
    subset,
)  # isort: skip


def upper(p, observed):
    return float((1 + (p >= observed - 1e-10).sum()) / (len(p) + 1))


def study(d):
    rng = np.random.default_rng(377)
    z = d["label"] == "A"
    times = d["time"]
    x = projection(d["dist"], d["date"])
    shuffles = randomize(z, d["date"], rng, 19999)
    observed = effect(d)
    null = refit(x, shuffles, gained(times))
    observed["p"] = upper(null, observed["adjusted"])
    for label in ["date", "origin", "merged"]:
        observed[label] = bootstrap(d, label, rng)
    observed["pass"] = bool(
        observed["p"] <= 0.05
        and observed["adjusted"] >= 5
        and all(observed[k]["ci"][0] > 0 for k in ("date", "origin"))
    )
    grid = np.arange(1, 181)
    binary = (times[:, None] <= grid[None, :]).astype(float)
    gap = refit(x, z, binary)
    shuffled_gap = refit(x, shuffles, binary)
    curves = {
        "maximum": float(gap.max()),
        "first_max_second": int(grid[gap.argmax()]),
        "p_for_maximum": upper(shuffled_gap.max(1), gap.max()),
        "selected": {t: float(gap[t - 1]) for t in TIMES},
    }
    result = {
        "primary": observed,
        "curve": curves,
        "all_180": effect(d, 180),
        "responders_only": effect(subset(d, np.isfinite(times))),
        "treatment": {},
        "separate_shorts": {},
    }
    for key in ["A", "B", "C", "BC"]:
        result["treatment"][key] = report(subset(d, np.isin(d["label"], list(key))))
        if key in ("B", "C"):
            result["separate_shorts"]["A-" + key] = effect(subset(d, z | (d["label"] == key)))
    omit = [effect(subset(d, d["date"] != s))["adjusted"] for s in np.unique(d["date"])]
    result["sensitivity"] = {"date_omitted": [min(omit), max(omit)]}
    for k in ["origin", "merged"]:
        result["sensitivity"][k] = effect(d, keys=(k,))
        result["sensitivity"]["date_" + k] = effect(d, keys=("date", k))
    return result


if __name__ == "__main__":
    result = study(load())
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result)
