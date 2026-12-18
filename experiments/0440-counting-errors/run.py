import json

import counting as c

if __name__ == "__main__":
    r = c.main()
    (c.HERE / "results.json").write_text(json.dumps(r, indent=1, allow_nan=False) + "\n")
    print(r["bounds"]["guaranteed"])
    for k, q in r["sensitivity"].items():
        print(k, *[round(v, 4) for v in q.values() if isinstance(v, float)])
