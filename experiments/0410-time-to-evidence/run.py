import json

import short_session as a

if __name__ == "__main__":
    scores = a.run()
    (a.HERE / "results.json").write_text(json.dumps(scores, allow_nan=False, indent=1) + "\n")
    print(scores["sustained"], scores["hour"], scores["false"])
    for k, z in scores["whole"].items():
        print(
            k, {a: b for a, b in z.items() if a != "hours_quartiles"}, round(z["hours_quartiles"][2], 1)
        )
    for k, z in scores["short"]["yoked"].items():
        print(
            k,
            z["n"],
            z.get("windows"),
            z.get("recordings25"),
            z.get("eligible25"),
            [
                round(z.get(a, -1), 3)
                for a in (
                    "coverage1",
                    "adjusted1",
                    "coverage25",
                    "adjusted25",
                    "count25",
                    "alone25",
                    "alone",
                    "impossible",
                )
            ],
        )
