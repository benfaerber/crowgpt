"""Fixed day-two ordering test and diagnostic contrasts."""

import json
import sys

import numpy as np
from calls import HERE, OUT, project, save
from period import periods
from sequence import (
    block_mean,
    features,
    ordering,
    partitions,
    ranks,
    result,
    runs,
    segments,
    traces,
)

# isort: split
from paired import paired_stats


def describe(u, test=False):
    v = np.asarray(u)
    v = v[np.isfinite(v)]
    if not len(v):
        return {"n": 0}
    return paired_stats(v, test)


def rankstat(u, test=False):
    v = np.asarray(u) - 0.5
    z = describe(v, test)
    if z["n"]:
        z["rank"] = z.pop("mean") + 0.5
        z["median"] += 0.5
        for k in ["ci", "leave_one_range"]:
            if k in z:
                z[k] = np.asarray(z[k]) + 0.5
    return z


def primary(d, g, b, test):
    z = result(d, g, b)
    r = rankstat(z.pop("ranks"), test)
    z["half_change_hz"] = describe(z.pop("shift_hz"))
    z["within_call_hz"] = describe(z.pop("fall_hz"))
    z["pitch"] = r
    if test:
        z["passes"] = r["n"] >= 5 and r["rank"] > 0.5 and r["p"] < 0.05
    return z


def alt_order(d, g, b):
    tests = {}
    for name in [
        "acf",
        "free",
        "on",
        "off",
        "tight",
        "mean",
        "snr",
        "peak",
        "length",
        "conf",
        "score",
        "upper",
    ]:
        tests[name] = rankstat(ranks(d, g, b, name))
    for desc in [
        "level",
        "adjacent",
        "nonadjacent",
        "first_last_removed",
        "short",
        "long",
        "louder",
        "guard",
        "same_length",
        "both_match",
        "similar_pitch",
        "concordant",
    ]:
        values = []
        for v in g:
            n = len(v)
            i, j = np.indices((n, n))

            def gap(key, v=v, i=i, j=j):
                x = d[key][v]
                return abs(x[i] - x[j])

            def both(x, i=i, j=j):
                return x[i] & x[j]

            m = d["mean"][v]
            p = d["pitch"][v]
            masks = {
                "level": gap("mean") <= 1,
                "adjacent": j == i + 1,
                "nonadjacent": j > i + 1,
                "first_last_removed": (i > 0) & (j < n - 1),
                "short": both(d["length"][v] < 0.4),
                "long": both(d["length"][v] >= 0.4),
                "louder": both(m >= np.median(m)),
                "guard": d["start"][v][j] - d["end"][v][i] > 0.2,
                "same_length": gap("length") < 0.050,
                "both_match": (gap("length") < 0.050) & (gap("mean") <= 1),
                "similar_pitch": gap("pitch") <= 24,
                "concordant": both(abs(d["free"][v] - p) < 15),
            }
            values.append(ordering(p, masks[desc]))
        tests[desc] = rankstat(block_mean(b, values))
    return tests


def phase(d, g, b):
    if not g:
        return {}
    rng = np.random.default_rng(246)
    scores = []
    for v in g:
        y = d["pitch"][v]
        z = np.array([ordering(np.roll(y, i)) for i in range(len(y))])
        scores.append(z[np.r_[0, rng.integers(0, len(y), 20000)]])
    s = np.stack(scores)
    q = np.mean([s[v].mean(0) for v in b], 0)
    assert abs(ranks(d, g, b).mean() - q[0]) < 1e-8
    return {
        "observed": q[0],
        "null": np.percentile(q[1:], [2.5, 50, 97.5]),
        "p": np.mean(q >= q[0] - 1e-10),
    }


def check_settings(d, x):
    def evaluate(z, gap=0.75, m=5, dist=30, slower=False):
        h = runs(z, gap, m)
        if slower:
            h = [v for v in h if np.median(z["gap"][v[1:]]) > 0.75]
        b = partitions(z, h, dist)
        out = {"runs": len(h), "clusters": len(b)}
        if h:
            y = ranks(z, h, b)
            out.update(rank=y.mean(), positive=np.sum(y > 0.5))
        return out

    return {
        "gap": {
            str(gap): evaluate(d, gap) for gap in [0.45, 0.60, 0.75, 1.0, 1.5, 3.0]
        },
        "minimum": {str(m): evaluate(d, m=m) for m in [3, 4, 5, 6, 8, 10]},
        "cluster": {str(k): evaluate(d, dist=k) for k in [0, 60, 120, 300]},
        "snr": {
            str(th): evaluate(features(x, segments(x, threshold=th)))
            for th in [5, 6, 8, 9]
        },
        "slower": evaluate(d, 3.0, slower=True),
    }


def prolonged(d, g, b):
    # Within runs with both kinds, inspect position of prolonged sounds.
    x = d["length"] >= 0.45
    result = {"all_prolonged": x.sum(), "in_runs": sum(x[v].sum() for v in g)}
    delta = []
    after = []
    before = []
    for v in g:
        u = x[v]
        if not u.any() or u.all():
            delta.append(np.nan)
            continue
        ix = np.arange(len(v)) / (len(v) - 1)
        delta.append(ix[u].mean() - ix[~u].mean())
        i = v[u]
        for h, j in [(before, i), (after, i + 1)]:
            h.extend([float(min(5, d["gap"][l])) for l in j if 0 < l < len(x)])
    result["difference_in_position"] = describe(block_mean(b, delta))
    for key, vals in [("previous_gap", before), ("following_gap", after)]:
        if vals:
            result[key] = np.percentile(vals, [25, 50, 75])
    return result


def recording(k, d, g, x):
    f = json.loads((OUT / f"day{k}.json").read_text())
    r = project(k)
    z = r["level"]
    assert np.allclose(np.diff(r["t"]), 0.1)
    f["windows"] = len(z)
    f["db_percentiles_1_50_95_99"] = np.percentile(z, [1, 50, 95, 99])
    f["below_minus90"] = np.sum(z < -90)
    f["largest_baseline_jump_15s"] = np.max(abs(np.diff(x["noise"][1500::3000])))
    f["noise_quartiles"] = np.percentile(x["noise"], [25, 50, 75])
    # Adult-like sound activity. Only adjacent, non-overlapping windows.
    t = r["t"][(r["adult"] > 0.5) & (z > -32)]
    groups = np.split(t, np.where(np.diff(t) > 3)[0] + 1) if len(t) else []
    f["loud_adult_like_groups"] = len(groups)
    f["adult_like_windows"] = len(t)
    for sec in [3, 10, 30, 60]:
        f[f"runs_within_{sec}s_of_adult"] = [
            sum(
                np.any((t < d["start"][v[0]] - 0.225) & (t >= d["start"][v[0]] - sec))
                for v in g
            ),
            sum(
                np.any((t > d["end"][v[-1]] + 0.225) & (t <= d["end"][v[-1]] + sec))
                for v in g
            ),
        ]
    f["overlapping"] = sum(
        np.any((t >= d["start"][v[0]] - 0.225) & (t <= d["end"][v[-1]] + 0.225))
        for v in g
    )
    return f


def measure(k):
    x = traces(k)
    q = segments(x)
    d = features(x, q)
    g = runs(d)
    b = partitions(d, g)
    out = primary(d, g, b, k == 2)
    print("primary", k, out, flush=True)
    d["acf"], d["free"] = periods(k, q)
    sel = np.concatenate(g) if g else np.empty(0, dtype=int)
    diagnostics = {}
    for axis in ("acf", "free"):
        diff = abs(d[axis][sel] - d["pitch"][sel])
        use = diff[np.isfinite(diff)]
        diagnostics[axis] = {
            "n": len(use),
            "above_15hz": sum(use > 15),
            "median_error": np.median(use) if len(use) else None,
        }
    out.update(
        eligible=len(q),
        period_check=diagnostics,
        recording=recording(k, d, g, x),
        controls=alt_order(d, g, b),
        rotation=phase(d, g, b),
        settings=check_settings(d, x),
        prolonged=prolonged(d, g, b),
    )
    np.savez(OUT / f"bursts{k}.npz", **d)
    return out


if __name__ == "__main__":
    days = [int(z) for z in sys.argv[1:]] or [1, 2]
    out = {str(k): measure(k) for k in days}
    save(HERE / "results.json" if days == [1, 2] else OUT / "partial.json", out)
