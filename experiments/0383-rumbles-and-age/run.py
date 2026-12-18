import json

import numpy as np
import younger as y


def run():
    rows, days, receivers = y.sample()
    rng = np.random.default_rng(383)
    primary, (values, groups, draws) = y.compare(rows, permute=(rng, 19999))
    tests = {
        "caller": y.resample(values, np.arange(len(values)), rng),
        "group": y.resample(values, groups, rng),
        "p": float((1 + (draws >= primary["mean"] - 1e-12).sum()) / 20000),
        "null_mean": float(draws.mean()),
    }
    checks = {
        k: y.compare([r for r in rows if r.call.context == k])[0]
        for k in sorted({r.call.context for r in rows})
    }
    checks.update(
        {
            "same_sex": y.compare(rows, same_sex=True)[0],
            "same_day": y.compare(rows, common=True)[0],
            "adult": y.compare([v for v in rows if v.adult])[0],
            "no_shared_dates_or_recipients": y.compare(
                [v for v in rows if v.call.date not in days and v.call.receiver not in receivers]
            )[0],
            "any_age_gap": y.compare(rows, gap=1)[0],
        }
    )
    return {
        "records": len(rows),
        "primary": primary,
        "tests": tests,
        "checks": checks,
        "passes": primary["mean"] >= 0.6
        and tests["p"] <= 0.05
        and min(tests[k]["score"][0] for k in ("caller", "group")) > 0.5,
    }


if __name__ == "__main__":
    result = run()
    (y.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result)
