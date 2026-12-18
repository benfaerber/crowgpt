import json

import interruptions as i

if __name__ == "__main__":
    job = i.Run("0424 Adult returns after interruptions", list(i.SPECS))
    records = i.pw.family_records()
    out = {"draws": i.N, "offsets": len(i.SHIFTS) - 1}
    for key, opts in i.SPECS.items():
        with job.stage(key) as st:
            out[key] = v = i.score(records, st, **opts)
        for k in i.KEYS if key == "main" else ["five"]:
            r = v[k]
            print(
                key,
                k,
                r["real_n"],
                r["eligible_draws"],
                [
                    round(a * 100, 2)
                    for a in r["real"]
                    + r["shift"]
                    + [r["real_difference"], r["shift_difference"], r["difference_after_shift"]]
                ],
                r["p"],
            )
    main = out["main"]["five"]
    out["passes"] = main["shift_difference"] <= -0.03 and max(main["cohorts_shift"]) < 0
    (i.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
