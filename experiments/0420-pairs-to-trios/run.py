import json

import primate_profiles as p

if __name__ == "__main__":
    pairs, trios, sex, audit = p.mt.read()
    out = {"inventory": audit, **p.study(pairs, trios, sex, audit["clock_hz"])}
    (p.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(out["passed"], {k: v for k, v in out["which"].items() if k != "details"})
    for key, v in out["transfer"].items():
        if "shape" in v:
            z = v["shape"]
            print(
                key,
                z["birds"],
                v["references"],
                v["queries"],
                z["wins"],
                z["p"],
                z["top1_trials"],
                v["same_sex"],
                v["median"]["wins"],
                v["calls"]["wins"],
            )
