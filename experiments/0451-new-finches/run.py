import json

import second_day as sd

if __name__ == "__main__":
    series, audit = sd.ps.read()
    results = sd.main(series)
    for name, obj in [("audit", audit), ("results", results)]:
        (sd.ps.HERE / (name + ".json")).write_text(json.dumps(obj, allow_nan=False, indent=1) + "\n")
    print(results["main"]["reference"])
    for name, v in results.items():
        if not isinstance(v, dict):
            continue
        print(
            name,
            [round(v["reference"][k]["score"], 3) for k in ("female", "male", "pooled")],
            round(v["top1"], 3),
        )
