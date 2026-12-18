import json

import mate_order as mo

if __name__ == "__main__":
    series, _ = mo.ps.read()
    z = mo.run(series)
    (mo.HERE / "results.json").write_text(json.dumps(z, indent=1, allow_nan=False) + "\n")
    for sex in mo.ps.TYPES:
        v = z[sex]
        print(
            sex, {k: round(w["hits"][0], 2) for k, w in v.items() if isinstance(w, dict) and "hits" in w}
        )
        print(v["switch"], v["identical"], v["by_position"])
    for k, v in z.items():
        if k not in mo.ps.TYPES:
            print(k, v)
