import json

import compare_turns as ct


def main():
    e = ct.edge
    job = e.Run("0427 Adult calls around the last pulse", ["compare", *ct.SPECS, "boundary"])
    result = {}
    with job.stage("compare") as stage:
        rec = e.se.pw.family_records()
        data = []
        for i, s in enumerate(rec):
            data.extend(e.rows(s))
            if i % 10 == 0 or i + 1 == len(rec):
                stage.update(i + 1, len(rec))
    for key in ct.SPECS:
        with job.stage(key):
            r = result[key] = ct.summarize(data, key)
            print(
                key,
                [
                    (
                        r[g]["cases"],
                        *[
                            round(100 * a, 2)
                            for a in [
                                r[g]["five"]["real"],
                                r[g]["five"]["control"],
                                r[g]["five"]["change"],
                            ]
                        ],
                    )
                    for g in ct.GROUPS
                ],
                r["comparison"]["five"],
            )
    with job.stage("boundary"):
        r = result["main"]
        d = r["comparison"]["five"]
        result["passes"] = bool(
            min(r["inside"]["per_young"] + r["later"]["per_young"])
            and r["later"]["five"]["change"] >= 0.05
            and d["contrast"] >= 0.05
            and min(d["cohorts"]) > 0
        )
        result["boundaries"] = {str(w): ct.cutoff(data, w) for w in [250, 500, 1000]}
        ref = json.loads(
            (e.HERE.parent / "0426-when-the-control-hears-the-case" / "results.json").read_text()
        )["far"]["all"]
        a = result["uninterrupted"]["inside"]
        assert a["cases"] == ref["cases"] and abs(a["ten"]["change"] - ref["all_diff"]) < 1e-12
        (e.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
