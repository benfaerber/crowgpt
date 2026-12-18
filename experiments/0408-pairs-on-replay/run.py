import json

import replay_pairs as m


def run():
    work = m.B.audit.c.Run("0408 Natural call pairs on replay", ["project", "score"])
    with work.stage("project") as stage:
        data, labels = m.read()
        stage.update(1, 1)
    with work.stage("score") as stage:
        result = m.calculate(data, labels)
        stage.update(1, 1)
    return result


if __name__ == "__main__":
    scores = run()
    (m.HERE / "results.json").write_text(json.dumps(scores, indent=2, allow_nan=False) + "\n")
    print(scores["starts"], scores["passes"])
    for k, v in scores.items():
        if isinstance(v, dict) and "rates" in v:
            print(
                k,
                v["pairs"],
                [round(100 * x, 3) for x in v["rates"]],
                [
                    (
                        name,
                        z["n"],
                        z.get("positive"),
                        round(z.get("mean", 0) * 100, 3),
                        round(z.get("p", 1), 4),
                    )
                    for name in ("source", "recipient", "disjoint")
                    for z in (v[name],)
                ],
            )
