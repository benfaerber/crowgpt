import json

import hidden_count as hc

if __name__ == "__main__":
    r = hc.main(hc.au.calls(next(hc.au.SOURCE.glob("*.xlsx"))))
    (hc.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    for g in r["grid"]:
        print(*list(g.values())[:-1])
    for key in ["same_opponents", "caller", "similar_size", "all"]:
        print(
            key,
            [
                (g["necessarily_more"], g["necessarily_less"], g["groups_all_more"])
                for g in r[key]["table"]
            ],
        )
