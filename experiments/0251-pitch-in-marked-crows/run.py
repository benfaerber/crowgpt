"""Count-validated sequences from the marked series, with nested weights."""

import numpy as np
from notes import HERE, combine, load, metrics, summarize

# isort: split
from marked import by, save


def subset(g, mincalls=3, agree=True, fast=False, include_single=False, test=False):
    h = []
    for r in g:
        d = r["d"]
        n = len(d["start"])
        if agree and r["count"] != n:
            continue
        if not include_single and np.isfinite(d["pitch"]).sum() < mincalls:
            continue
        if fast and np.any(d["gap"][1:] > 0.75):
            continue
        h.append(r | {"s": metrics(d)})
    bird = []
    for v in by(h, "bird").values():
        assert len({r["territory"] for r in v}) == 1
        bird.append({"territory": v[0]["territory"], "s": combine([r["s"] for r in v])})
    territory = [combine([r["s"] for r in z]) for z in by(bird, "territory").values()]
    out = {
        "files": len(h),
        "calls": sum(len(r["d"]["start"]) for r in h),
        "birds": len(bird),
        "territories": len(territory),
    }
    if not h:
        return out
    d = {k: np.concatenate([r["d"][k] for r in h]) for k in h[0]["d"]}
    out["measured"] = np.isfinite(d["pitch"]).sum()
    out["within_measured"] = np.isfinite(d["fall"]).sum()
    for k in ("acf", "free"):
        x = abs(d[k] - d["pitch"])
        u = x[np.isfinite(x)]
        out[k + "_check"] = {
            "n": len(u),
            "over15": np.sum(u > 15),
            "median_error": np.median(u) if len(u) else None,
        }
    out["by_territory"] = summarize(territory, test)
    out["by_bird"] = summarize([r["s"] for r in bird])
    if test:
        a = out["by_territory"]["pitch"]
        out["passes"] = a["n"] >= 5 and a["rank"] > 0.5 and a["p"] < 0.05
    return out


def short(x):
    a = x.copy()
    for key in ["by_territory", "by_bird"]:
        if key in a:
            a[key] = {
                k: w
                for k, w in a[key].items()
                if k in ("pitch", "within_hz", "shift_hz", "proportion_rise", "mean_hz")
            }
    return a


def main():
    g = load()
    out = {}
    for label, age in [("beg", "juvenile"), ("call", "juvenile"), ("call", "adult")]:
        h = [r for r in g if r["label"] == label and r["age"] == age]
        key = age + "_" + label
        a = subset(h, test=label == "beg")
        print(
            key, a["files"], a["by_territory"]["pitch"], a["by_territory"]["within_hz"]
        )
        alt = {
            "two": {"mincalls": 2},
            "five": {"mincalls": 5},
            "rapid": {"fast": True},
            "any_count": {"agree": False},
            "all": {"include_single": True},
            "solitary": {"include_single": True},
        }
        out[key] = {"matched": a}
        for k, kw in alt.items():
            z = h if k != "solitary" else [r for r in h if r["count"] == 1]
            out[key][k] = short(subset(z, **kw))
        for sex in ("female", "male"):
            out[key][sex] = short(subset([r for r in h if r["sex"] == sex]))
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
