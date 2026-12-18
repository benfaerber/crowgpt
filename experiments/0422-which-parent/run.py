import json

import parent_match as p

if __name__ == "__main__":
    sessions, _ = p.sm.kt.load()
    out = {}
    for k, opts in (
        ("main", {}),
        ("twin", {"cross": True}),
        ("reverse", {"mode": "reverse"}),
        ("opening", {"mode": "opening"}),
        ("answer", {"mode": "answer"}),
        ("tag", {"tag": True}),
        ("alternate", {"alternate": True}),
        ("long", {"limit": 10000}),
    ):
        r = out[k] = p.compare(sessions, **opts)
        print(
            k, r["decisions"], r["profile"], [round(r[j]["score"], 3) for j in ("one", "median", "rate")]
        )
    w = out["main"]
    out["passes"] = w["cohorts"] == 5 and w["profile"]["score"] >= 0.75 and w["profile"]["p"] <= 0.05
    (p.HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
