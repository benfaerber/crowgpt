import json

import edited_alarms as ea

if __name__ == "__main__":
    out = ea.run()
    (ea.HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    for k in ("main", "strict", "unseen"):
        print(k, out[k]["brier"], out[k]["passes"])
    print(
        {
            k: (q["trials"], q["brier"]["first"], q["brier"]["second_chance"])
            for k, q in out["subsets"].items()
        }
    )
