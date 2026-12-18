import json

import pulse_wait as v

if __name__ == "__main__":
    records = [(s, v.openings(s)) for s in v.family_records()]
    out = {}
    for k, opts in (
        ("main", {}),
        ("tight", {"tolerance": 50}),
        ("loose", {"tolerance": 200}),
        ("unique", {"unique": True}),
        ("tag", {"tag": True}),
        ("later", {"late": True}),
    ):
        out[k] = z = v.summarize(records, **opts)
        print(k, z["pairs"], z["unique_controls"], z["outcomes"]["primary"], z["p"])
    w = out["main"]["outcomes"]["primary"]
    out["passes"] = w["change"] <= -0.03 and max(w["cohorts"]) < 0
    (v.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
