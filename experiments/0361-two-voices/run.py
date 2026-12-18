"""Score true unordered pairs. Keep each date and each companion intact."""

import json
from math import comb

import numpy as np
from classify import take
from double import HERE, OUT
from paired_voice import counts, masks, shared, shuffle, summarize
from rooks import load

DRAWS = 19999


def overview(keys, avg, null, resample, uniform, nd):
    col = keys.index("voice")
    actual = avg[col]
    p = (1 + int(np.sum(null >= actual - 1e-12))) / (1 + len(null))
    out = {
        "dates": nd,
        "means": dict(zip(keys, avg.tolist())),
        "uniform": float(uniform),
        "shuffle": float(null.mean()),
        "p": p,
        "intervals": {},
        "gains": {},
    }
    for j, key in enumerate(keys):
        out["intervals"][key] = np.quantile(resample[:, j], [0.025, 0.975]).tolist()
        out["gains"][key] = np.quantile(resample[:, col] - resample[:, j], [0.025, 0.975]).tolist()
    return out


def main():
    _, groups = load()
    with np.load(OUT / "features.npz", allow_pickle=False) as z:
        raw = dict(z)
    results = {}
    rng = np.random.default_rng(361)
    scores, permuted, boot, uniform = [], [], [], []
    for year in (2020, 2022):
        g = groups[year]
        part = take(raw, year)
        with np.load(OUT / f"pred-{year}.npz", allow_pickle=False) as z:
            pred = dict(z)
        covered = pred.pop("covered")
        truth = part["names"]
        days = part["date"]
        keys = list(pred)
        n = np.column_stack([counts(p, truth) for p in pred.values()])
        s = np.vstack([(n[days == d] == 2).mean(0) for d in np.unique(days)])
        nd = len(s)
        samples = rng.multinomial(nd, np.full(nd, 1 / nd), size=20000) @ s
        null = shuffle(pred["voice"], truth, days, rng, DRAWS)
        u = 1 / comb(g.size, 2)
        scores.append(s)
        permuted.append(null)
        boot.append(samples)
        uniform.append(u * nd)
        row = overview(keys, s.mean(0), null / nd, samples / nd, u, nd)
        row["subsets"] = {
            k: {name: summarize(n[:, j], days, mask) for j, name in enumerate(keys)}
            for k, mask in masks(part, g, covered).items()
        }
        row["shared"] = {k: shared(g, part, pred, k) for k in ("all", "same_sex", "same_mic")}
        results[str(year)] = row
        print(
            year,
            row["means"],
            row["shuffle"],
            row["p"],
            row["subsets"]["all"]["voice"],
            row["shared"]["all"],
        )
    all_days = np.vstack(scores)
    total = len(all_days)
    joint = overview(
        keys, all_days.mean(0), sum(permuted) / total, sum(boot) / total, sum(uniform) / total, total
    )
    joint["lead"] = bool(
        joint["means"]["voice"] >= 2 * joint["shuffle"]
        and joint["p"] <= 0.05
        and all(v["means"]["voice"] > v["shuffle"] for v in results.values())
        and all(joint["gains"][k][0] > 0 for k in ("level", "duration"))
    )
    print(joint)
    results["pooled"] = joint
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
