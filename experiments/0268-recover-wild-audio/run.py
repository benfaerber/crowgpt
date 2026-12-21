"""Test whether an independent set of acoustic edges agrees with the clock linkage."""

import json

import numpy as np
from boundaries import HZ, bounds, contrast, evidence, optimize, sample
from link import HERE, OUT, by, counts, save


def align(jump, b):
    first = optimize(jump, b[:1])
    full = optimize(jump, b)
    l = first[0] if first else 0
    h = full[0] if full else 0

    def compare(shift):
        ev = evidence(jump, b[1:] + shift)
        return np.nan_to_num(ev).mean() if len(ev) and first else 0.0

    actual = compare(l)
    displaced = (compare(l - 60) + compare(l + 60)) / 2
    t = b + h
    future = evidence(jump, b[1:] + l)
    return {
        "first": first[0] / HZ if first else None,
        "full": full[0] / HZ if full else None,
        "initial_db": first[1] if first else 0.0,
        "all_db": full[1] if full else 0.0,
        "next_db": actual,
        "shift_db": displaced,
        "zero_db": compare(0),
        "on_db": np.nan_to_num(future[:, 0]).mean() if len(future) else 0.0,
        "off_db": np.nan_to_num(future[:, 1]).mean() if len(future) else 0.0,
        "missing_edges": int(np.isnan(future).sum()),
        "conservative": bool(
            first
            and full
            and len(b) > 1
            and t[0, 0] >= 0
            and t[-1, 1] < len(jump)
            and full[1] >= 8
            and actual >= 6
            and abs(h - l) <= 6
        ),
    }


def controls(f, b, jumps, groups):
    pool = [
        ref
        for ref, v in groups.items()
        if v[0]["who"] != f["who"] and b[-1, 1] < len(jumps[ref])
    ]
    return sorted(
        pool, key=lambda ref: (abs(np.log(groups[ref][0]["length"] / f["length"])), ref)
    )[:20]


def estimate(rows, measure):
    groups = by(rows, "who")
    a = np.array([np.mean([measure(r) for r in s]) for s in groups.values()])
    if not len(a):
        return None
    rng = np.random.default_rng(26802)
    return {
        "mean": a.mean(),
        "interval": np.percentile(
            rng.choice(a, (20000, len(a))).mean(axis=1), [2.5, 97.5]
        ),
        "recordists": len(a),
        "positive": int((a > 0).sum()),
        "files": len(rows),
    }


def register(files, arrays, control_files=None):
    jumps = {k: contrast(a) for k, a in arrays.items()}
    groups = by(control_files if control_files is not None else files, "ref")
    out = []
    for f in files:
        b = bounds(f)
        ref = f["ref"]
        link = align(jumps[ref], b)
        alt = controls(f, b, jumps, groups) if len(b) > 1 else []
        wrong = [align(jumps[t], b) for t in alt]
        link.update(
            controls=len(wrong),
            wrong_db=np.mean([x["next_db"] for x in wrong]) if wrong else None,
            wrong_pass=sum(w["conservative"] for w in wrong),
            decoded_length=(len(jumps[ref]) - 1) / HZ,
        )
        ev = []
        for r, (on, off) in zip(f["events"], b, strict=True):
            t = r.copy()
            for fit in ["first", "full"]:
                if link[fit] is not None:
                    t[fit + "_on"] = round(on / HZ + link[fit], 3)
                    t[fit + "_off"] = round(off / HZ + link[fit], 3)
            ev.append(t)
        out.append(f | link | {"events": ev})
    return out


def summarize(rows):
    multi = [x for x in rows if len(x["events"]) > 1]
    paired = [x for x in multi if x["controls"]]
    strong = [x for x in multi if x["conservative"]]
    return {
        "all": counts(rows),
        "multiple": counts(multi),
        "no_first": sum(r["first"] is None for r in rows),
        "no_full": sum(r["full"] is None for r in rows),
        "length_difference_over_half_second": len(
            {r["ref"] for r in rows if abs(r["decoded_length"] - r["length"]) > 0.5}
        ),
        "subsequent_edges": sum((len(r["events"]) - 1) * 2 for r in multi),
        "unmeasurable": sum(r["missing_edges"] for r in multi),
        "contrasts": {
            k: estimate(multi, lambda r, k=k: r[k])
            for k in ["next_db", "shift_db", "zero_db", "on_db", "off_db", "all_db"]
        },
        "primary": estimate(multi, lambda r: r["next_db"] - r["shift_db"]),
        "wrong_recordings": estimate(paired, lambda r: r["wrong_db"]),
        "over_wrong": estimate(paired, lambda r: r["next_db"] - r["wrong_db"]),
        "wrong_searches": sum(r["controls"] for r in paired),
        "wrong_pass": sum(r["wrong_pass"] for r in paired),
        "conservative": counts(strong),
    }


def run():
    assert (HERE / "LOCK.md").exists()
    results = {"coverage": json.loads((OUT / "coverage.json").read_text())}
    aligned = []
    for dev, key in [(True, "development"), (False, "validation")]:
        rows = register(*sample(dev))
        results[key] = summarize(rows)
        print(key, results[key]["primary"], results[key]["over_wrong"], flush=True)
        aligned.extend(rows)
    assert len(by(aligned, "who")) == sum(
        results[k]["all"]["recordists"] for k in ["development", "validation"]
    )
    results["total"] = summarize(aligned)
    save(OUT / "aligned.json", aligned)
    save(HERE / "results.json", results)


if __name__ == "__main__":
    run()
