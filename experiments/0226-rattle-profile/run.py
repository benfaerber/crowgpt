"""Explore label group differences across dates, equipment and descriptions."""

import numpy as np
from profiles import HERE, KEYS, contrast, fit, records, save, summarize


def evaluate(g, model):
    if not g:
        return {"n": 0}
    x = [[r[k] for k in KEYS] for r in g]
    return contrast(
        [r | {"pred": p} for r, p in zip(g, model.decision_function(x), strict=True)]
    )


def main():
    g = records()
    rows = [r for r in g if r["who"] in ("lc", "mave")]
    train = [r for r in rows if r["half"] == 0]
    dev = {r["device"] for r in train}
    h = [r for r in rows if r["half"] == 1]
    out = {
        "shared_devices": len(
            {r["device"] for r in rows if r["who"] == "lc"}
            & {r["device"] for r in rows if r["who"] == "mave"}
        )
    }
    for name in ["lc", "mave", "other"]:
        q = out[name] = summarize([r for r in g if r["who"] == name])
        print(
            name,
            q["n"],
            q["days"],
            q["certain"],
            q["usable"],
            np.round(list(q["values"].values()), 2),
            [(k, q[k]["after"], q[k]["before"]) for k in ("tone", "click")],
            q["same_day"],
        )
    model = fit(train)
    for key, a in [
        ("development", train),
        ("test", h),
        ("other_device", [r for r in h if r["device"] not in dev]),
        ("both_years", [r for r in rows if r["year"] >= "2025"]),
        ("same_year", [r for r in rows if r["year"] == "2026"]),
        ("unmarked", [r for r in h if r["unmarked"]]),
        ("clean_test", [r for r in h if r["certain"]]),
        ("certain", [r for r in rows if r["certain"]]),
        ("both_filters", [r for r in h if r["certain"] and r["unmarked"]]),
    ]:
        q = out[key] = evaluate(a, model)
        print(
            key,
            q.get("lc"),
            q.get("mave"),
            q["n"],
            *[
                np.round(q[k]["auc"], 3)
                for k in ("interior", "terminal", "pred")
                if k in q
            ],
        )
    # Make full equipment separation possible by training on only the most common device for each group.
    from collections import Counter

    largest = {
        Counter(r["device"] for r in rows if r["who"] == name).most_common(1)[0][0]
        for name in ["lc", "mave"]
    }
    seen = [r for r in rows if r["device"] in largest]
    rest = [
        r
        for r in rows
        if r["device"] not in largest and r["day"] not in {z["day"] for z in seen}
    ]
    q = out["device_transfer"] = evaluate(rest, fit(seen))
    print("device_transfer", q.get("lc"), q.get("mave"), q.get("pred", {}))
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
