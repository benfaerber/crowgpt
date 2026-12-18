import json

import doublet as m


def run():
    work = m.pm.sd.c.Run("0407 Two scheduled sounds", ["assign", "score"])
    with work.stage("assign") as stage:
        data = m.read()
        stage.update(1, 1)
    with work.stage("score") as stage:
        result = {
            "fast": m.evaluate(data, 0.5),
            "slow": m.evaluate(data, 1.0),
            "all_fast": m.evaluate(data, 0.5, True),
        }
        result["passes"] = m.passed(result["fast"])
        stage.update(1, 1)
    return result


if __name__ == "__main__":
    scores = run()
    (m.HERE / "results.json").write_text(json.dumps(scores, indent=2, allow_nan=False) + "\n")
    print("passes", scores["passes"])
    for group in ("fast", "slow", "all_fast"):
        for k, z in scores[group].items():
            if z["subjects"] and (
                group == "fast" or k in ("primary", "count", "before_a", "before_b", "from250")
            ):
                print(
                    group,
                    k,
                    z["subjects"],
                    z["n"],
                    [round(100 * x, 3) for x in z["prob"]],
                    round(z["mean"] * 100, 3),
                    round(z["p"], 4),
                    z["positive"],
                    round(100 * z.get("above_independence", 0), 3),
                )
