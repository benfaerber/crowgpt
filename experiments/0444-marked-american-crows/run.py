import json

import mark_score as ms

if __name__ == "__main__":
    d = ms.ma.read()
    job = ms.ma.Run("0444 Same territory and sex", ["juvenile", "adult"])
    (ms.HERE / "audit.json").write_text(json.dumps(ms.ma.audit(d), indent=1, allow_nan=False) + "\n")
    results = {}
    for stage in ("juvenile", "adult"):
        with job.stage(stage) as st:
            r = ms.main(d, stage, st)
            results[stage] = r
            print(stage, r["primary"], r["reference"])
            print({k: round(v.get("rank", -1), 3) for k, v in r.items() if isinstance(v, dict)})
    (ms.HERE / "results.json").write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
