"""One value per date. Positive means more or stronger after the rattle."""

import json
from collections import defaultdict

import numpy as np
from pulse import HERE, OUT, save


def index():
    return json.loads((OUT / "index.json").read_text())


def qualified(t, weak=False):
    return (
        t["n"] >= (6 if weak else 8)
        and 50 <= t["rate_ms"] <= 85
        and t["strength"] >= (15 if weak else 20)
    )


def main_train(r, weak=False):
    return next((t for t in r["g"] if qualified(t, weak)), None)


def tone(x):
    return bool(x is not None and x["fall"] >= 9 and x["fall"] >= x["rise"] + 1)


def primary(half, weak=False, category="positive", length=180):
    return [
        r | {"train": main_train(r, weak)}
        for r in index()
        if r["category"] == category and r["half"] == half and r["duration"] <= length
    ]


def stats(rows):
    by = defaultdict(list)
    for date, x, y in rows:
        by[date].append((x, y))
    if not by:
        return {"n": 0, "days": 0}
    a = np.array([np.mean(v, 0) for v in by.values()])
    d = a[:, 0] - a[:, 1]
    rng = np.random.default_rng(215)
    w = rng.exponential(size=(10000, len(a)))
    ci = np.quantile((w @ d) / w.sum(1), [0.025, 0.975])
    q = d[abs(d) > 1e-9]
    if len(q) <= 18:
        arr = np.zeros(1)
        for value in q:
            arr = np.r_[arr + value, arr - value]
        p = np.mean(arr >= q.sum() - 1e-8)
        method = "exact"
    else:
        n = 199999
        ge = 0
        for start in range(0, n, 10000):
            size = min(10000, n - start)
            flips = 2 * rng.integers(0, 2, size=(size, len(q)), dtype="i1") - 1
            ge += int(np.sum(flips @ q >= q.sum() - 1e-8))
        p = (1 + ge) / (1 + n)
        method = "Monte Carlo"
    return {
        "n": len(rows),
        "days": len(a),
        "positive": int(sum(d > 1e-9)),
        "ties": int(sum(abs(d) <= 1e-9)),
        "mean": a.mean(0).tolist(),
        "difference": [d.mean(), *ci],
        "median": np.median(d),
        "tail": p,
        "method": method,
    }


def compare(data):
    g = [r for r in data if r["train"]]
    after = [r for r in g if r["train"]["after"] is not None]
    h = [r for r in after if r["train"]["before"] is not None]

    def pairs(key="before"):
        return stats(
            [
                (r["date"], r["train"]["after"]["fall"], r["train"][key]["fall"])
                for r in h
                if r["train"][key]
            ]
        )

    return {
        "total": len(data),
        "detected": len(g),
        "after": len(after),
        "clear": sum(tone(r["train"]["after"]) for r in after),
        "primary": pairs(),
        "inside": pairs("inside"),
        "rising": stats(
            [
                (r["date"], r["train"]["after"]["fall"], r["train"]["after"]["rise"])
                for r in h
            ]
        ),
        "steady": stats(
            [
                (r["date"], r["train"]["after"]["fall"], r["train"]["after"]["steady"])
                for r in h
            ]
        ),
        "binary": stats(
            [
                (r["date"], tone(r["train"]["after"]), tone(r["train"]["before"]))
                for r in h
            ]
        ),
        "after_yes": sum(tone(r["train"]["after"]) for r in h),
        "before_yes": sum(tone(r["train"]["before"]) for r in h),
    }


def baseline(rows, controls):
    def level(r):
        t = r["train"]
        return np.array([t is not None, bool(t and tone(t["after"]))], float)

    g = []
    for r in rows:
        c = [
            level(s)
            for s in controls
            if s["date"] == r["date"]
            and s["device"] == r["device"]
            and s["site"] == r["site"]
            and 0.5 <= s["duration"] / r["duration"] <= 2
        ]
        if c:
            g.append((r["date"], level(r), np.mean(c, 0)))
    return {
        k: stats([(d, a[i], b[i]) for d, a, b in g])
        for i, k in enumerate(["rattle", "ending"])
    }


def main():
    out = {}
    for n in [0, 1]:
        rows = primary(n)
        out[str(n)] = res = {}
        for tag, subset in [
            ("main", rows),
            ("coo", [r for r in rows if r["coo"]]),
            ("unmarked", [r for r in rows if not r["coo"]]),
            ("lc", [r for r in rows if r["lc"]]),
            ("other", [r for r in rows if not r["lc"]]),
            ("mave", [r for r in rows if r["mave"]]),
            ("weak", primary(n, True)),
        ]:
            t = res[tag] = compare(subset)
            c = t["primary"]
            print(
                n,
                tag,
                t["total"],
                t["detected"],
                t["clear"],
                c["n"],
                c["days"],
                c.get("positive"),
                np.round(c.get("difference", []), 2),
                c.get("tail"),
            )
        res["controls"] = baseline(rows, primary(n, category="comparison"))
        print("controls", res["controls"]["rattle"].get("mean"))
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
