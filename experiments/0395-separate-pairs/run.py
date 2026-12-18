import json

import segments as s


def run():
    cases = {
        "main": {},
        "combined": {"combined": True},
        "clear": {"strict": True},
        "rate": {"fs": 24414.0625},
        "merged": {"merge": True},
    }
    return {k: s.score(*s.inventory(**opts)) for k, opts in cases.items()}


if __name__ == "__main__":
    result = run()
    (s.HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for k, v in result.items():
        print(
            k,
            v.get("n"),
            v.get("estimate", {}).get("n"),
            v.get("estimate", {}).get("mean"),
            v.get("positive"),
            v.get("estimate", {}).get("p"),
            v.get("rotation", {}).get("p"),
        )
    print(
        {
            k: [v["marks"], v["n"], round(1000 * v["gain"], 1) if v["n"] else None]
            for k, v in result["main"]["by_pair"].items()
        }
    )
