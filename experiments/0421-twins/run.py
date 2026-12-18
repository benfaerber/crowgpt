import json

import sibling_match as s

if __name__ == "__main__":
    groups, audit = s.kt.load()
    subset = [g for g in groups if g.column > 0]
    old = sum(t.who == 2 for g in subset for t in g.calls)
    young = sum(t.who < 2 for g in subset for t in g.calls)
    assert (old, young) == (22703, 53363)
    audit["nine_columns"] = {"adults": old, "young": young, "sessions": len(subset)}
    out = {"audit": audit, "without_first": s.analyze(subset)}
    for key, options in (
        ("main", {}),
        ("same", {"mode": "same"}),
        ("pool", {"mode": "pool"}),
        ("sibling", {"mode": "sibling"}),
        ("reverse", {"mode": "reverse"}),
        ("long", {"limit": 10000}),
        ("first", {"first": True}),
        ("tag", {"tag": True}),
    ):
        v = out[key] = s.analyze(groups, **options)
        print(
            key,
            v["trials"],
            v["cohorts"],
            v.get("profile"),
            [round(v[k]["score"], 3) for k in ("rate", "median", "one") if k in v],
        )
    v = out["main"]
    out["passes"] = v["cohorts"] == 5 and v["profile"]["score"] >= 0.75 and v["profile"]["p"] <= 0.05
    (s.kt.HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
