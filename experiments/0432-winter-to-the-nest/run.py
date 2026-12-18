import json

import season_score as ss


def main():
    job = ss.nm.Run("0432 Recognizing nest callers", ["validate", "transfer"])
    with job.stage("validate"):
        data = ss.sa.read()
        checks = ss.audit(data)
        (ss.nm.HERE / "alignment.json").write_text(json.dumps(checks, indent=1, allow_nan=False) + "\n")
        print(
            checks["winter"],
            checks["nest"],
            "mean level peaks",
            [r["first_peak"] for r in checks["audio"]],
        )
    with job.stage("transfer"):
        results = ss.main_scores(data)
        (ss.nm.HERE / "results.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
        for k, v in results.items():
            if k == "passes":
                print(k, v)
            else:
                print(k, *(round(v[z]["rank"], 4) for z in ("A", "B")), v["pooled"])


if __name__ == "__main__":
    main()
