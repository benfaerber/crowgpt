import json

import recruits as rc

if __name__ == "__main__":
    out = rc.describe(rc.load())
    (rc.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    for k, v in out["groups"].items():
        print(k, v["arms"]["5_over_1"], v["order_fit"], v["fixed_schedule"])
    print(out["groups"]["pooled"]["pair"])
