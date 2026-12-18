import json

import comparison as c


def main():
    job = c.se.Run("0425 Same point in the adult call", ["match", *c.SPECS])
    out = {}
    with job.stage("match"):
        records = [(s, *c.se.select(s)) for s in c.se.pw.family_records()]
    for key, opts in c.SPECS.items():
        with job.stage(key):
            out[key] = q = c.summary(records, **opts)
            focus = q["results"]["ten"]
            print(
                key,
                q["available"],
                q["matched"],
                q["distinct"],
                q["per_youngster"],
                [round(100 * focus[w], 2) for w in ["actual", "control", "delta"]],
                focus["p_lower"],
            )
    main = out["main"]
    r = main["results"]["ten"]
    out["passes"] = bool(
        r["delta"] <= -0.03 and min(main["per_youngster"]) and max(r["cohort_differences"]) < 0
    )
    (c.se.HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
