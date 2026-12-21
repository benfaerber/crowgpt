"""Pair the two sides of each rattle and estimate the order of the ending sounds."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from track import HERE, OUT, F, assess, hooded, labeled, novel, save, stats


def falling(t):
    return bool(t and t["fall"])


def distribution(v):
    return np.percentile(v, [10, 50, 90]).tolist() if len(v) else []


def paired(g, extra=""):
    a = "after" + extra
    b = "before" + extra
    pairs = [r for r in g if r[a] is not None and r[b] is not None]
    out = {"total": len(g), "pairs": len(pairs)}
    for label, fn in [
        ("fall", falling),
        ("rise", lambda t: bool(t and t["rise"])),
        ("confirmed", lambda t: bool(falling(t) and t.get("check"))),
        ("stationary", lambda t: bool(t and not t["rise"] and not t["fall"])),
        ("track", bool),
    ]:
        out[label] = {
            "after": sum(fn(r[a]) for r in pairs),
            "before": sum(fn(r[b]) for r in pairs),
            "test": stats([(r["group"], fn(r[a]), fn(r[b])) for r in pairs]),
        }
    y = [r[a] for r in pairs if falling(r[a])]
    out["acoustic"] = {
        k: distribution([t[k] for t in y if k in t])
        for k in [
            "start",
            "end",
            "duration",
            "hz1",
            "hz2",
            "delta",
            "ac1",
            "ac2",
            "agreement",
            "level",
        ]
    }
    out["period_available"] = sum("check" in t for t in y)
    out["template_match"] = sum(r["reference"] and falling(r[a]) for r in pairs)
    out["template_only"] = sum(r["reference"] and not falling(r[a]) for r in pairs)
    return out


def order(g):
    h = [
        r
        for r in g
        if r["click_eligible"]
        and r["after_long"] is not None
        and r["before_long"] is not None
    ]
    out = {}
    for key in ["after", "before"]:
        z = [
            (r[key + "_long"], r[key + "_click"])
            for r in h
            if falling(r[key + "_long"]) and r[key + "_click"]
        ]
        sign = 1 if key == "after" else -1
        gaps = [b["gap"] - sign * a["end" if sign == 1 else "start"] for a, b in z]
        out[key] = {
            "eligible": len(h),
            "both": len(z),
            "separate": sum(d > 12 for d in gaps),
            "clearance_ms": distribution(gaps),
            "conservative": sum(
                bool(d > 12 + b["width"] / 2) for d, (_, b) in zip(gaps, z, strict=True)
            ),
        }
    return out


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    jobs = {
        "dev": hooded(0, 8),
        "test": hooded(1, 8),
        "american": labeled(8),
        "archive": [r for r in novel() if r["grade"] == "R"],
    }
    out = {}
    traces = {}
    with (
        F.Run("0227 independent pitch", ["measure"]).stage("measure") as stage,
        ProcessPoolExecutor(5) as pool,
    ):
        i = 0
        for name, h in jobs.items():
            traces[name] = []
            for r, z in zip(h, pool.map(assess, h), strict=True):
                traces[name].append(z | {"id": r["id"]})
                i += 1
                stage.update(i, sum(map(len, jobs.values())))
    save(OUT / "traces.json", traces)
    g = traces["test"]
    traces.update(
        unmarked=[r for r in g if not r["coo"]],
        lc=[r for r in g if r["lc"]],
        mave=[r for r in g if r["mave"]],
        archive_american=[
            r for r in traces["archive"] if r["species"] == "american-crow"
        ],
    )
    for name, h in traces.items():
        p = paired(h)
        z = out[name] = {"main": p, "extended": paired(h, "_long"), "order": order(h)}
        print(
            name,
            p["pairs"],
            [
                (k, p[k]["after"], p[k]["before"], p[k]["test"].get("tail"))
                for k in ["fall", "rise", "confirmed"]
            ],
            "extended",
            z["extended"]["pairs"],
            z["extended"]["fall"]["after"],
            z["extended"]["fall"]["before"],
        )
        if name == "test":
            print(p["acoustic"], z["order"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
