import json

import stimulus as m


def run():
    work = m.b.audit.c.Run("0403 Original sound and replay responses", ["separate", "transfer"])
    with work.stage("separate") as stage:
        train, test, labels = m.read()
        stage.update(1, 1)
    with work.stage("transfer") as stage:
        result = m.predict(train, test, labels)
        stage.update(1, 1)
    return result


if __name__ == "__main__":
    result = run()
    (m.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    a = result["audit"]
    print(
        a["train_rows"],
        a["train_listeners"],
        a["test_rows"],
        sorted(a["weights"].items(), key=lambda z: abs(z[1]), reverse=True)[:7],
    )
    for name, v in result.items():
        if isinstance(v, dict) and "source" in v:
            print(
                name,
                v["n"],
                v["yes"],
                [
                    (k, z["n"], z.get("positive"), round(z.get("mean", 0), 4), round(z.get("p", 0), 5))
                    for k in ("source", "recipient", "disjoint")
                    for z in (v[k],)
                ],
            )
