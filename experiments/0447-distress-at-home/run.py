import json

import nest_visit as nv

if __name__ == "__main__":
    rows, audit = nv.read()
    out = nv.main(rows)
    out["audit"] = audit
    print(audit, out["primary"])
    for key, d in out.items():
        if isinstance(d, dict) and "train" in d and "score" in d["train"]:
            print(
                key,
                [
                    (k, v["wins"], v["ties"], round(v["score"], 3), round(v["p"], 3))
                    for k, v in d.items()
                    if isinstance(v, dict)
                ],
            )
    print(out["fixed"]["common"])
    (nv.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
