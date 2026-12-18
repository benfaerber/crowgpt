"""Summarize matched rhythms by session, then by bird."""

import numpy as np
import pairsets as ps
import rhythm as r


def inventory(d):
    side, t, day, seg = (d[k] for k in ("side", "t", "day", "segment"))
    counts = np.bincount(side, minlength=2)
    start = np.r_[0, 1 + np.flatnonzero(np.diff(seg))]
    stop = np.r_[start[1:] - 1, len(t) - 1]
    near = 0
    for k in (0, 1):
        clock = t + seg * (np.ptp(t) + 2 * r.LIMIT)
        other = clock[side != k]
        now = clock[side == k]
        span = np.searchsorted(other, now + 50_000) - np.searchsorted(other, now - 50_000, side="right")
        near += int((span > 0).sum())
    return {
        "detected": int(d["rows"]),
        "calls": len(t),
        "counts": counts.tolist(),
        "days": len(set(day)),
        "gaps": int(d["gaps"]),
        "time_disagreements": int(d["mismatch"]),
        "span_hours": float(np.sum(t[stop] - t[start]) / 3.6e9),
        "median_duration": float(np.median(d["end"] - t) / 1e6),
        "near_50": near,
        "fraction_near_50": near / len(t),
    }


def row(stats):
    x = stats[0]
    n = int(x[0])
    res = {"n": n}
    if n:
        res.update(
            paired=float(x[1] / (2e6 * n)),
            crossed=float(x[2] / (2e6 * n)),
            direction=float(0.5 + 0.5 * x[3] / n),
        )
    for label, guard in [("all", False), ("guard", True)]:
        m, v = r.estimates(stats, guard)
        res[label] = {
            "n": int(m[0]),
            "gain": float(v[0]),
            "shifted": float(v[1:].mean()),
            "zero_draws": int((m[1:] == 0).sum()),
        }
    return res


def summarize(ids, stats, info, minimum, guard):
    ids = list(ids)
    cohort = {k: r.estimates(stats[k], guard) for k in ids}
    kept = [k for k in ids if cohort[k][0][0] >= minimum]
    result = {
        "total": len(ids),
        "included": len(kept),
        "ids": kept,
        "available": int(sum(cohort[k][0][0] for k in ids)),
    }
    if not ids:
        return result
    result["calls"] = sum(info[k]["calls"] for k in ids)
    result["near_50"] = sum(info[k]["near_50"] for k in ids) / result["calls"]
    result["median_hours"] = float(np.median([info[k]["span_hours"] for k in ids]))
    result["median_duration"] = float(np.median([info[k]["median_duration"] for k in ids]))
    if not kept:
        return result
    n = np.stack([cohort[k][0] for k in kept])
    data = np.stack([cohort[k][1] for k in kept])
    mean = data.mean(0)
    diff = data[:, 0] - data[:, 1:].mean(1)
    result.update(
        n=int(n[:, 0].sum()),
        gain=float(mean[0]),
        rotation=float(mean[1:].mean()),
        excess=float(diff.mean()),
        range=np.quantile(mean[1:], [0.025, 0.975]).tolist(),
        p=float(np.mean(mean >= mean[0] - 1e-12)),
        median=float(np.median(diff)),
        positive=int((diff > 1e-12).sum()),
        pooled=float(np.average(data[:, 0], weights=n[:, 0])) if n[:, 0].sum() else None,
    )
    return result


def analysis(design, stats, info, minimum=25, guard=False):
    # design maps session id to (condition, tuple of living subjects).
    groups = {k: [] for k in sorted({d[0] for d in design.values()})}
    for sid, (label, subjects) in design.items():
        groups[label].append(sid)
    results = {label: summarize(ids, stats, info, minimum, guard) for label, ids in groups.items()}
    excess = {}
    raw = {}
    for k in design:
        _, values = r.estimates(stats[k], guard)
        raw[k] = float(values[0])
        excess[k] = float(values[0] - values[1:].mean())
    replay = {k: design[k][1][0] for k in results["yoked"]["ids"]}
    live = {k: design[k][1] for k in results["live"]["ids"]}
    for label, subset in [("live", live), ("late", {k: v for k, v in live.items() if k >= 27})]:
        if label == "late":
            results[label] = summarize(
                [k for k in groups["live"] if k >= 27], stats, info, minimum, guard
            )
        separate = ps.disjoint(subset)
        results[label]["disjoint"] = summarize(separate, stats, info, minimum, guard)
        results[label]["omit_bird"] = ps.leave_vertex(subset, excess)
        results[label]["matched"] = ps.pair_test(subset, replay, excess)
        results[label]["uncorrected"] = ps.pair_test(subset, replay, raw)
    live = results["live"]
    paired = live["matched"]["all"]
    passed = bool(
        live["included"]
        and live["gain"] >= 0.01
        and live["p"] <= 0.05
        and live["positive"] * 2 > live["included"]
    )
    step = bool(
        passed
        and paired["n"] >= 6
        and paired["mean"] >= 0.01
        and paired["p"] <= 0.05
        and paired["positive"] * 2 > paired["n"]
    )
    return {"live_transfer": passed, "live_over_yoked": step, "groups": results}
