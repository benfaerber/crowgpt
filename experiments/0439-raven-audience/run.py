import json

import audience as a

if __name__ == "__main__":
    rows = a.calls(next(a.SOURCE.glob("*.xlsx")))
    r = a.analyze(rows)
    (a.HERE / "results.json").write_text(json.dumps(r, allow_nan=False, indent=1) + "\n")
    print(r["descriptive"], r["experiments"]["rate"]["dyad"])
    print(r["transfer"])
