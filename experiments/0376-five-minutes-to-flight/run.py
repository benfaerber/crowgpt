"""Report every planned comparison, including less favorable horizons."""

import json

import numpy as np
from roost import HERE, read, ticks
from roost_forecast import alarms, comparison, performance


def study():
    days = read()
    rng = np.random.default_rng(376)
    grid = [t for day in days for t in ticks(day)]
    minute = [t for day in days for t in ticks(day, 1, 1)]
    mismatched = [d for d in days if abs(d.decline - d.first) > 1.000001]
    audit = {
        "mornings": len(days),
        "series": len({d.roost for d in days}),
        "sites": len({d.site for d in days}),
        "first_before_largest": sum(d.first < d.largest for d in days),
        "absent_seconds": int(sum(np.isnan(d.db).sum() for d in days)),
        "mornings_missing_power": sum(int(np.isnan(d.db).any()) for d in days),
        "mismatch_gt_1min": len(mismatched),
        "max_abs_min": max(abs(d.decline - d.first) for d in days),
        "grid_ticks": len(grid),
        "positive_ticks": sum(t.lead <= 6 for t in grid),
    }
    plans = {
        "primary": (2, 12),
        "seven": (7, 17),
        "twelve": (12, 22),
        "one": (1, 7),
        "rain": (2, 12),
        "intact": (2, 12),
    }
    out = {"audit": audit}
    for name, (a, b) in plans.items():
        out[name] = {}
        for k in ["level", "rise", "median", "previous"] if name == "primary" else ["level", "rise"]:
            out[name][k] = comparison(
                minute if name == "one" else grid,
                a,
                b,
                k,
                rng,
                rain=name == "rain",
                check=name == "intact",
                width=1 if name == "one" else 5,
            )
    small, big = sorted([out["primary"][k] for k in ("level", "rise")], key=lambda r: r["p"])
    small["holm_p"] = min(1.0, small["p"] * 2)
    big["holm_p"] = max(small["holm_p"], big["p"])
    # Audit after seeing a negative association with the earlier baseline.
    out["posthoc"] = {
        "previous_same_rain": comparison(grid, 2, 12, "previous", rng, rain=True),
        "previous_intact": comparison(grid, 2, 12, "previous", rng, check=True),
    }
    out["operating"] = {key: alarms(grid, key) for key in ("level", "rise", "clock")}
    out["quiet"] = performance(grid, np.zeros(len(grid), bool))
    return out


if __name__ == "__main__":
    result = study()
    print(result["audit"])
    for k in ["primary", "seven", "twelve", "one", "rain", "intact"]:
        for method, r in result[k].items():
            print(
                k,
                method,
                r["cases"],
                r["comparisons"],
                r["wins"],
                r["rate"],
                r["ci"],
                r["p"],
                r.get("holm_p"),
                r["descriptive"],
            )
    for k, v in result["operating"].items():
        print(k, v["pooled"])
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
