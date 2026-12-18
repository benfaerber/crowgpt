"""Is the one-second result specific to fine timing within activity windows?"""

import itertools
import json
from collections import Counter
from pathlib import Path

import numpy as np
from phase import Windows, observed
from rooks import SECOND, by_day, features, load, score

HERE = Path(__file__).resolve().parent
TITLES = ("rank", "mate_close", "other_close", "bins_mate", "bins_other")


def compare(obs, null):
    return {
        k: {
            "observed": float(x),
            "expected": float(sims.mean()),
            "null_interval": np.quantile(sims, [0.025, 0.975]).tolist(),
            "p_high": float((1 + np.sum(sims >= x - 1e-12)) / (len(sims) + 1)),
        }
        for k, x, sims in zip(TITLES, obs, null)
    }


def restricted(g, x):
    """Fix who is partnered. Relabel the paired birds among themselves within sex."""
    indices = [[i for i in g.partners if g.sex[i] == sex] for sex in sorted(set(g.sex))]
    permutations = [np.asarray(list(itertools.permutations(ix))) for ix in indices]
    size = len(permutations[0]) * len(permutations[1])
    order = np.tile(np.arange(g.size), (size, 1))
    order[:, indices[0]] = np.repeat(permutations[0], len(permutations[1]), axis=0)
    order[:, indices[1]] = np.tile(permutations[1], (len(permutations[0]), 1))
    return np.concatenate([score(g, x, chunk) for chunk in np.array_split(order, 50) if len(chunk)])


def strong_rivals(g, n):
    """Only face alternatives with at least as many later coincidences (before normalization)."""
    close, later = n[1:]
    wins = {}
    for i, j, rivals, _ in g.comparisons():
        rival = [k for k in rivals if later[i, k] >= later[i, j] and later[i, k] > 0]
        if rival:
            wins[i, j] = 0.5 + 0.5 * np.sign(close[i, j] - close[i, rival]).mean()
    return {"directed_links": len(wins), "mean": float(np.mean(list(wins.values()))) if wins else None}


def lags(g, files):
    """Do not restrict to the five-second bins for the lag profile."""
    idx = {n: i for i, n in enumerate(g.names)}
    times = [[], []]
    gaps = [[], []]
    for events in files.values():
        named = [m for m in events if m.call]
        for p, a in enumerate(named):
            i = idx[a.name]
            for b in named[p + 1 :]:
                dt = b.start - a.start
                if dt > 3 * SECOND:
                    break
                if a.name != b.name:
                    mate = int(idx[b.name] in g.partners.get(i, ()))
                    times[mate].append(dt)
                    if dt <= SECOND:
                        gaps[mate].append(b.start - a.end)
    out = {}
    for k, group in enumerate(["other", "mate"]):
        gap = np.array(gaps[k])
        out[group] = {
            "tenths": np.histogram(times[k], np.arange(31) * 100000)[0].tolist(),
            "overlap": int(sum(gap < 0)),
            "n": len(gap),
            "gap_ms_quartiles": (np.quantile(gap, [0.25, 0.50, 0.75]) / 1000).tolist(),
            "gap_0_to_500ms": int(sum((0 <= gap) & (gap <= 500000))),
        }
    return out


def diagnose(g, f, w, pair, linked):
    out = {
        "opportunities": [int(pair.sum()), int((~pair).sum())],
        "bin_opportunities": [int(linked.sum()), int((~linked).sum())],
        "lags": lags(g, f),
        "link_counts": [],
        "date_counts": [],
        "checks": {},
    }
    ordered_days = sorted({s[:8] for s in f})
    for day in ordered_days:
        ix = (w.date == int(day)) & pair
        out["date_counts"].append([int(ix.sum()), int(w.close[ix].sum())])
    for i, j, _, _ in g.comparisons():
        if i < j:
            ix = w.edge == g.size * i + j
            out["link_counts"].append([i, j, int(ix.sum()), int(w.close[ix].sum())])
    for mode in (
        "all_named",
        "two",
        "no_barrier",
        "not_social",
        "no_note",
        "alone",
        "shift",
        "3s",
        "10s",
        "odd",
        "even",
    ):
        sub = f
        if mode in ("odd", "even"):
            dates = ordered_days[int(mode == "even") :: 2]
            sub = {s: values for s, values in f.items() if s[:8] in dates}
        width = {"3s": 3, "10s": 10}.get(mode, 5)
        subw = Windows.build(g, sub, width, 2.5 if mode == "shift" else 0, mode)
        out["checks"][mode] = {
            "opportunities": len(subw.edge),
            "calls": int(subw.n.sum()),
            "close": int(subw.close.sum()),
            "rank": float(score(g, subw.excess(subw.close))),
        }
    counts = by_day(g, f)
    out["rivals"] = strong_rivals(g, counts.sum(0))
    out["max_day_calls"] = int(counts[:, 0].trace(axis1=1, axis2=2).max())
    out["delete_day_rank"] = [float(score(g, features(counts.sum(0) - day)[0])) for day in counts]
    out["observed_same_sex"] = float(score(g, features(counts.sum(0))[0]))
    return out


def main():
    files, groups = load()
    rng = np.random.default_rng(341)
    results, status = {}, []
    pooled_obs = pooled_null = 0
    for year in (2020, 2022):
        g, f = groups[year], files[year]
        w = Windows.build(g, f)
        obs, pair, linked = observed(g, w)
        null = w.rotations(g, rng)
        weight = np.array([len(g.partners) / 16, 1, 1, 1, 1])
        pooled_obs += weight * obs
        pooled_null += weight[:, None] * null
        summary = compare(obs, null)
        report = diagnose(g, f, w, pair, linked)
        status.append(restricted(g, features(by_day(g, f).sum(0))[0]) * weight[0])
        results[str(year)] = {"rotation": summary, **report}
        print(year, summary, report["checks"])
    results["pooled"] = compare(pooled_obs, pooled_null)
    target = sum(
        results[str(year)]["observed_same_sex"] * len(groups[year].partners) / 16
        for year in (2020, 2022)
    )
    a, b = status
    all_count = len(a) * len(b)
    at_least = sum(int(np.sum(a + x >= target - 1e-12)) * m for x, m in Counter(b).items())
    results["fix_paired_status"] = {
        "observed": float(target),
        "relabelings": all_count,
        "at_least": at_least,
        "p": at_least / all_count,
    }
    print("pooled", results["pooled"], results["fix_paired_status"])
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
