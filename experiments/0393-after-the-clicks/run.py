from quality import HERE, power, samples, summary  # isort: skip
import json

from crowgpt.progress import Run


def run():
    items, counts = samples()
    result = {"labels": counts}
    options = {
        "primary": {},
        "earlier": {"measure": "before"},
        "onset": {"measure": "early"},
        "simultaneous": {"measure": "together"},
        "durations": {"close": True},
        "history": {"prior": True},
        "both": {"close": True, "prior": True},
        "change": {"switch": True},
        "without_type": {"no_type": True},
        "without_bout": {"no_bout": True},
        "without_guard": {"no_margin": True},
    }
    fit = Run("0393 Another whale enters", ["quality", "sensitivity"])
    with fit.stage("quality") as stage:
        for j, (k, opts) in enumerate(options.items()):
            result[k] = summary(items, **opts)
            stage.update(j + 1, len(options))
    with fit.stage("sensitivity") as stage:
        if not result["primary"]["passes"]:
            result["sensitivity"] = power(items)
        stage.update(1, 1)
    return result


if __name__ == "__main__":
    result = run()
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["labels"])
    for k, d in result.items():
        if "effect" not in d:
            continue
        z = d["effect"]
        print(
            k,
            d["n"],
            d["strata"],
            d["bouts"],
            z["n"],
            d["contrasts"],
            [round(x, 4) for x in d["rates"]],
            z["p"],
            d.get("rotation_p"),
            z["ci"],
        )
    print(result.get("sensitivity"))
