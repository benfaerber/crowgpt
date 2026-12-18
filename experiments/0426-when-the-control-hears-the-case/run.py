import json

import near_cases as n


def main():
    job = n.Run("0426 Nearest call bias", ["calls", "place", "summarize"])
    with job.stage("calls"):
        records = [(s, *n.se.select(s)) for s in n.se.pw.family_records()]
        reference = json.loads((n.comp.se.HERE / "results.json").read_text())
    with job.stage("place") as st:
        rows = n.all_rows(records, st)
    with job.stage("summarize"):
        out = {}
        for k, q in rows.items():
            out[k] = {}
            for mode in ("all", "matched", "pseudo"):
                out[k][mode] = y = n.summarize(q, mode)
                print(
                    k,
                    mode,
                    y["cases"],
                    y["eligible_fakes"],
                    [round(100 * y[j], 2) for j in n.LABELS[7:]],
                    round(100 * y["sole"], 2),
                )
        main = out["main"]
        for key, label in (("main", "all_diff"), ("nearest", "near_diff")):
            expected = reference[key]
            assert expected["matched"] == main["all"]["cases"]
            assert abs(expected["results"]["ten"]["delta"] - main["all"][label]) < 1e-12
        out["passes"] = main["pseudo"]["near_minus_all"] <= -0.03
        (n.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
