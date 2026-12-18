import json

import prior as a


def main():
    work = a.d.pm.sd.c.Run("0414 Already calling", ["slots", "compare"])
    with work.stage("slots") as stage:
        data = a.read()
        stage.update(1, 1)
    with work.stage("compare") as stage:
        out = a.evaluate(data)
        stage.update(1, 1)
    (a.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print("passes", out["passes"])
    for key, v in out.items():
        if isinstance(v, dict) and v["subjects"]:
            print(
                key,
                v["subjects"],
                v["n"],
                [round(100 * v[t], 2) for t in ("quiet", "recent", "difference")],
                v["positive"],
                round(v["p"], 4),
            )


if __name__ == "__main__":
    main()
