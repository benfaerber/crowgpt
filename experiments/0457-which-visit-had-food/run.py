import json

import visit_food as vf

if __name__ == "__main__":
    rows, audit = vf.link()
    out = vf.main(rows)
    out["audit"] = audit
    (vf.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(audit)
    for k, v in out["comparisons"].items():
        print(
            k,
            [
                (v[m]["n"], v[m]["wins"], v[m]["ties"])
                for m in ("beg_ratio", "beg_count", "beg_seconds", "beg_rate", "any")
            ],
        )
    print(out["single_visit"]["all"]["any"])
    print(out["reference"]["all"])
