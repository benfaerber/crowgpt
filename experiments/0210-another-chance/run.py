"""Separate changing eligibility from changed continuation in early-entry replay."""

import json
from collections import defaultdict

import numpy as np
from insertion import HERE, OUT, save


def estimate(rows, pair):
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        x = pair(r["a"], r["b"])
        if x is not None:
            by[r["who"]][r["id"]].append(x)
    n = sum(len(s) for v in by.values() for s in v.values())
    if not n:
        return {"n": 0}
    x = np.array(
        [np.mean([np.mean(t, axis=0) for t in v.values()], axis=0) for v in by.values()]
    )
    diff = x[:, 0] - x[:, 1]
    w = np.random.default_rng(210).exponential(size=(5000, len(x)))
    return {
        "n": n,
        "people": len(x),
        "means": x.mean(0).tolist(),
        "difference": [
            diff.mean(),
            *np.quantile((w @ diff) / w.sum(1), [0.025, 0.975]),
        ],
    }


def outcomes(rows, require):
    out = {"n": len(rows)}
    g = []
    for r in rows:
        a, b = r["a"], r["b"]
        if a.get("valid") and b.get("valid") and (not require or b["found"]):
            g.append(r)
    out["eligible"] = [
        sum(bool(r[k].get("valid") and (not require or r[k]["found"])) for r in rows)
        for k in ["a", "b"]
    ]
    out["continued"] = [
        sum(
            bool(r[k].get("valid") and (not require or r[k]["found"]) and r[k]["go"])
            for r in rows
        )
        for k in ["a", "b"]
    ]
    out["paired"] = estimate(g, lambda a, b: [a["go"], b["go"]])
    out["wait_ms"] = estimate(
        g, lambda a, b: [10 * min(a["wait"], 120), 10 * min(b["wait"], 120)]
    )
    out["timing_ms"] = estimate(
        g, lambda a, b: [a["delta"], b["delta"]] if a["go"] and b["go"] else None
    )
    return out


def main():
    raw = json.loads((OUT / "early.json").read_text())
    out = {}
    for tag in ["activity", "blind"]:
        rows = [r | {"a": r["entry"][tag], "b": r["control"][tag]} for r in raw]
        out[tag] = {}
        for label, g in [
            ("go", [r for r in rows if r["due"]]),
            ("end", [r for r in rows if not r["due"]]),
            ("all", rows),
        ] + [(str(p), [r for r in rows if r["phase"] == p]) for p in [0.25, 0.5, 0.75]]:
            result = outcomes(g, False)
            print(
                tag,
                label,
                result["n"],
                result["eligible"],
                result["continued"],
                result["paired"]["n"],
                np.round(result["paired"].get("difference", []), 3),
                np.round(result["timing_ms"].get("difference", []), 1),
            )
            out[tag][label] = result
            out[tag][label + "_found"] = outcomes(g, True)
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
