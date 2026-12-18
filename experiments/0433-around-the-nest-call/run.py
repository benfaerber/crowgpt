import json

import nest_company as nc

if __name__ == "__main__":
    job = nc.Run("0433 Around nest calls", ["match and compare"])
    with job.stage("match and compare"):
        r = nc.analyse()
        (nc.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
        for k, v in r["both"].items():
            print(
                k,
                v.get("birds"),
                v.get("fractions"),
                *[round(v.get(m, 0), 4) for m in ("case", "control", "difference", "p")],
            )
        print(r["network"])
