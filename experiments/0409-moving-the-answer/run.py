import json

import movement as m


def run():
    work = m.dt.pm.sd.c.Run("0409 Reply window contrasts", ["random", "replays"])
    result = {}
    targets = (0.5, 1.0, 1.5, 2.0)
    with work.stage("random") as stage:
        for i, t in enumerate(targets, 1):
            result[f"random_{t}"] = m.test_random(0.5, t)
            stage.update(i, 5)
        result["slow_1.0"] = m.test_random(1.0, 1.0)
        stage.update(5, 5)
    with work.stage("replays") as stage:
        for i, t in enumerate(targets, 1):
            data, labels = m.rp.read(int(t * 1_000_000))
            result[f"replay_{t}"] = m.test_natural(data, labels)
            stage.update(i, len(targets))
        result["overlap"] = m.overlap(labels)
    result["passes"] = m.passes(result)
    return result


if __name__ == "__main__":
    scores = run()
    (m.HERE / "results.json").write_text(json.dumps(scores, allow_nan=False, indent=1) + "\n")
    print(scores["passes"], scores["overlap"])
    for key, table in scores.items():
        if key in ("overlap", "passes"):
            continue
        for name, z in table.items():
            if name not in ("main", "silent") and not key.endswith("0.5"):
                continue
            if "components" not in z:
                continue
            r = z.get("source", z["recipient"])
            g = z["components"]
            print(
                key,
                name,
                g["n"],
                *(round(100 * g[k], 3) for k in ("early", "late", "gain")),
                r["positive"],
                r["n"],
                round(r["p"], 5),
                flush=True,
            )
