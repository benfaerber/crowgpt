"""Use documented condition and side identities only after scoring both directions."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import pairsets as ps  # isort: skip

import numpy as np
from scipy.stats import binomtest


def mean_test(values):
    x = np.asarray(values)
    if len(x) == 0:
        return {"n": 0}
    k = int((x > 1e-12).sum())
    return {
        "n": len(x),
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "positive": k,
        "ties": int((abs(x) <= 1e-12).sum()),
        "p": float(binomtest(k, len(x), 0.5, alternative="greater").pvalue),
    }


def contrasts(keys, stats, listener, counts, design):
    """Positive values mean the true living listener wins."""
    margin = {}
    for key in keys:
        k = listener[key]
        pair = stats[key]
        a, b = pair[k], pair[1 - k]
        x, y = counts[key][k], counts[key][1 - k]
        margin[key] = [
            a["excess"] - b["excess"],
            a["actual"] - b["actual"],
            (x - y) / (x + y),
            a["excess"],
            b["excess"],
            a["actual"],
            b["actual"],
        ]
    if not margin:
        return {}
    result = {}
    focal = sorted({design[k][1][0] for k in keys})
    population = [
        np.mean([margin[k] for k in keys if design[k][1][0] == bird], axis=0) for bird in focal
    ]
    for tag, rows in [("sessions", list(margin.values())), ("subjects", population)]:
        x = np.array(rows)
        result[tag] = {
            name: mean_test(x[:, i]) for i, name in enumerate(["adjusted", "unadjusted", "activity"])
        }
        result[tag].update(
            living=float(x[:, 3].mean()),
            playback=float(x[:, 4].mean()),
            living_rate=float(x[:, 5].mean()),
            playback_rate=float(x[:, 6].mean()),
            differences=x[:, 0].tolist(),
        )
    return result


def scores(design, stats, listener, counts, minimum):
    cohort = {label: [] for label in sorted({v[0] for v in design.values()})}
    for k, (label, _) in design.items():
        if min(u["matched"] for u in stats[k]) >= minimum:
            cohort[label].append(k)
    cohort["early"] = [k for k in cohort["live"] if k <= 26]
    cohort["late"] = [k for k in cohort["live"] if k > 26]
    small = {k: min(u["excess"] for u in stats[k]) for k in cohort["live"] + cohort["yoked"]}
    out = {}
    for tag, ids in cohort.items():
        summary = {"n": len(ids), "ids": ids}
        if ids:
            matrix = np.array([[u["excess"] for u in stats[k]] for k in ids])
            weaker = matrix.min(1)
            summary.update(
                mean_min=float(weaker.mean()),
                higher=float(matrix.max(1).mean()),
                median_min=float(np.median(weaker)),
                range=np.quantile(weaker, [0, 1]).tolist(),
                above_five=int(np.count_nonzero(weaker > 0.05)),
                all_matched=sum(v["matched"] for k in ids for v in stats[k]),
            )
            if tag in ("live", "late", "early"):
                pairs = {k: design[k][1] for k in ids}
                replay = {k: design[k][1][0] for k in cohort["yoked"]}
                summary["matched"] = ps.pair_test(pairs, replay, small)
                summary["omit_bird"] = ps.leave_vertex(pairs, small)
            else:
                summary.update(contrasts(ids, stats, listener, counts, design))
        out[tag] = summary
    who = out["yoked"].get("subjects", {}).get("adjusted", {"n": 0})
    pair = out["late"].get("matched", {}).get("all", {"n": 0})
    ok = bool(who["n"] and who["positive"] >= 0.8 * who["n"] and who["p"] <= 0.05)
    return {
        "identify": ok,
        "two_way": ok and pair["n"] >= 6 and pair["mean"] >= 0.05 and pair["p"] <= 0.05,
        "groups": out,
    }
