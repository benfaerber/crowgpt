"""Compare the direction of pitch change within and across calls."""

import numpy as np
from collection import HERE, by, inventory, selection
from extract import records

# isort: split
from marked import save
from notes import combine, metrics, segment, summarize
from sequence import partitions, runs


def choose(r, axis="beg", m=5, gap=0.75, overlap=False, floor=0.0, peak=1.0):
    a = r["d"]
    near = a["near_" + axis] if axis else np.full(len(a["start"]), 5.0)
    use = np.flatnonzero(near > floor)
    d = segment(a, use)
    d["score"] = near[use] - (peak - 1)
    g = runs(d, gap=gap, m=m)
    if overlap:
        secs = r["beg"] if r["kind"] == "review" else r["ordinary"]
        g = [
            v
            for v in g
            if any(np.any((d["start"][v] < t + 1) & (d["end"][v] > t)) for t in secs)
        ]
    return d, g


def file_stats(r, **kw):
    d, g = choose(r, **kw)
    if not g:
        return
    b = partitions(d, g)
    values = [metrics(segment(d, v)) for v in g]
    grouped = [combine([values[j] for j in block]) for block in b]
    i = np.concatenate(g)
    f = d["fall"][i]
    p = d["pitch"][i]
    return {
        "who": r["who"],
        "s": combine(grouped),
        "bursts": len(i),
        "runs": len(g),
        "clusters": len(b),
        "paired": np.isfinite(f).sum(),
        "rising": np.sum(f > 0),
        "falling": np.sum(f < 0),
        "measured": np.isfinite(p).sum(),
        "free_agrees": np.isfinite(d["concordant"][i]).sum(),
    }


def cohort(g, test=False, brief=False, **kw):
    h = [z for r in g if (z := file_stats(r, **kw))]
    groups = by(h, "who")
    units = [combine([r["s"] for r in v]) for v in groups.values()]
    stat = summarize(units, test)
    if brief:
        stat = {
            k: v
            for k, v in stat.items()
            if k
            in (
                "pitch",
                "shift_hz",
                "within_hz",
                "proportion_rise",
                "free",
                "gap_order",
            )
        }
    out = {"files": len(h), "people": len(groups), "stat": stat}
    if h:
        out.update({k: sum(r[k] for r in h) for k in h[0] if k not in ("s", "who")})
    if test:
        z = stat.get("pitch", {})
        out["passes"] = (
            len(groups) >= 15 and z.get("rank", 0) > 0.5 and z.get("p", 1) < 0.05
        )
    return out


def main():
    a = selection()
    g = list(records())
    positive = [r for r in g if r["kind"] != "other"]
    out = {"input": inventory(a), "used": inventory(g), "dedup": len(a) - len(g)}
    for name, h in ({"positive": positive} | by(g, "kind")).items():
        out[name] = {
            "info": inventory(h),
            "primary": cohort(h, test=name == "positive"),
        }
        checks = {
            "three": {"m": 3},
            "slower": {"gap": 1.5},
            "all": {"axis": None},
            "generic": {"axis": "crow"},
            "stronger": {"floor": 1, "peak": 2},
            "generic_three": {"axis": "crow", "m": 3},
        }
        if name in ("review", "other"):
            checks.update(
                {
                    "overlap": {"overlap": True},
                    "generic_overlap": {"axis": "crow", "overlap": True},
                    "any_overlap_three": {"axis": None, "m": 3, "overlap": True},
                }
            )
        for key, settings in checks.items():
            out[name][key] = cohort(h, brief=key not in ("generic", "all"), **settings)
        print(
            name,
            out[name]["primary"]["people"],
            out[name]["primary"]["stat"].get("pitch"),
            flush=True,
        )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
