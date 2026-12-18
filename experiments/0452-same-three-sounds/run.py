import json

import twice_heard as th

if __name__ == "__main__":
    series, _ = th.ps.read()
    r = th.main(series)
    (th.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    for k, v in r.items():
        if isinstance(v, dict) and "reference" in v:
            print(
                k,
                [v[q]["choices"] for q in ("female", "male")],
                [(round(x["score"], 3), x["at_least"]) for x in list(v["reference"].values())[:3]],
            )
