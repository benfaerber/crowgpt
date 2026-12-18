import json

import quick_group as qg

if __name__ == "__main__":
    out = qg.both()
    print(out["passes"])
    for k, v in out["combined"].items():
        print(
            k,
            [round(out[s][k].get("test", out[s][k])["score"], 3) for s in "AB"],
            round(v["score"], 3),
            v["p"],
        )
    (qg.un.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
