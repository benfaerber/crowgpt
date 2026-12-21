"""Score cross-species detection against local date-matched descriptions."""

from collections import Counter, defaultdict

import numpy as np
from rattle import HERE, OUT, read, save
from scipy.stats import rankdata


def compare(a, b, k):
    return float(a[k] > b[k]) + 0.5 * float(a[k] == b[k])


def estimate(x, null=0.5):
    if not len(x):
        return {}
    a = np.array(x)
    rng = np.random.default_rng(213)
    w = rng.exponential(size=(5000, len(a)))
    flips = rng.choice([-1, 1], (19999, len(a)))
    return dict(
        **{("auc" if null == 0.5 else "difference"): a.mean()},
        dates_above=int(sum(a > null)),
        interval=np.quantile((w @ a) / w.sum(1), [0.025, 0.975]).tolist(),
        flip_tail=(1 + int(sum((flips @ (a - null)) >= (a - null).sum() - 1e-10)))
        / (1 + len(flips)),
    )


def analysis(records, ratio=2, who=None, both=False, split=None, limited=True):
    data = [
        r
        for r in records
        if (split is None or r["half"] == split)
        and (not limited or r["duration"] <= 180)
        and r["category"] != "excluded"
        and (not who or r[who])
    ]
    pos = [r for r in data if r["category"] == "positive"]
    controls = [r for r in data if r["category"] == "comparison"]
    by = defaultdict(list)
    for r in controls:
        by[r["date"], r["site"], r["device"]].append(r)
    matched = []
    for r in pos:
        ref = [
            t
            for t in by[r["date"], r["site"], r["device"]]
            if r["duration"] / ratio <= t["duration"] <= r["duration"] * ratio
            and (not both or t["both"] == r["both"])
        ]
        if ref:
            matched.append((r, ref))
    out = {
        "positive": len(pos),
        "comparison": len(controls),
        "matched": len(matched),
        "dates": len({r["date"] for r, v in matched}),
        "pairs": sum(len(v) for r, v in matched),
        "controls": len({t["id"] for _, v in matched for t in v}),
    }
    for k in ["score", "mean", "quiet", "energy", "duration"]:
        d = defaultdict(list)
        for r, g in matched:
            d[r["date"]].append(np.mean([compare(r, t, k) for t in g]))
        out[k] = estimate([np.mean(x) for x in d.values()])
        if pos and controls:
            ranks = rankdata([r[k] for r in pos + controls])
            out[k]["raw"] = (ranks[: len(pos)].mean() - (len(pos) + 1) / 2) / len(
                controls
            )
    out["minus_quiet"] = estimate(
        [
            np.mean(
                [
                    np.mean(
                        [compare(r, s, "score") - compare(r, s, "quiet") for s in g]
                    )
                    for r, g in matched
                    if r["date"] == day
                ]
            )
            for day in sorted({r["date"] for r, g in matched})
        ],
        null=0.0,
    )
    return out


def main():
    records = list(read())
    save(
        OUT / "scored.json",
        [
            {k: v for k, v in r.items() if k not in ["text", "path", "site", "device"]}
            for r in records
        ],
    )
    out = {"counts": dict(Counter(r["category"] for r in records))}
    for name, opt in [
        ("main", {}),
        ("dev", {"split": 0}),
        ("test", {"split": 1}),
        ("lc", {"who": "lc"}),
        ("mave", {"who": "mave"}),
        ("short", {"ratio": 1.5}),
        ("group", {"both": True}),
        ("extended", {"limited": False}),
    ]:
        s = out[name] = analysis(records, **opt)
        print(
            name,
            s["positive"],
            s["matched"],
            s["dates"],
            s["controls"],
            [
                round(s[k].get("auc", -1), 3)
                for k in ["score", "mean", "quiet", "energy", "duration"]
            ],
            s["score"].get("flip_tail"),
        )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
