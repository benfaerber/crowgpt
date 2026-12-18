import json

import listener_id as l


def main():
    work = l.audit.c.Run("0415 Identify listeners", ["enroll", "rank"])
    with work.stage("enroll") as stage:
        rows = l.read()
        stage.update(1, 1)
    with work.stage("rank") as stage:
        out = l.run(rows)
        stage.update(1, 1)
    (l.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(out["passes"], out["enrolled"])
    for k, v in out["panels"].items():
        s = v["main"]
        print(
            k,
            s["birds"],
            s["queries"],
            round(s["wins"], 3),
            s["p"],
            s["top1_trials"],
            s["top3_trials"],
            {m: round(t["wins"] * 100, 1) for m, t in v.items()},
        )


if __name__ == "__main__":
    main()
