import json

import departure_scan as ds

if __name__ == "__main__":
    out = ds.run()
    for k in ("leave", "reaction"):
        for key in ("group", "actor"):
            print(k, key, out[k][key])
    print(out["leave"]["conditional"])
    (ds.HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
