"""Timing-only partner retrieval, using table S1 as the target."""

import json

import numpy as np
from rooks import HERE, LABEL_SHA, by_day, features, load, score

DRAWS = 199_999
BOOT = 10_000
METRICS = ("first_second", "seconds_2_to_12", "first_relative_to_later")
PRIMARY = (2020, 2022)


def holm(p):
    order = np.argsort(p)
    out = np.empty_like(p)
    out[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return out


def metrics(x):
    return {k: np.round(np.asarray(value), 7).tolist() for k, value in zip(METRICS, x)}


def simulate(g, counts, rng):
    full = features(counts.sum(0))
    null, boot = [], []
    for offset in range(0, DRAWS, 10000):
        null.append(score(g, full, g.relabel(rng, min(DRAWS - offset, 10000))))
    for offset in range(0, BOOT, 500):
        indices = rng.integers(len(counts), size=(min(BOOT - offset, 500), len(counts)))
        boot.append(score(g, features(counts[indices].sum(1))))
    return np.hstack(null), np.vstack(boot).T


def summary(est, null, boot):
    p = (1 + np.sum(null >= est[:, None] - 1e-12, axis=1)) / (null.shape[1] + 1)
    return {
        "score": metrics(est),
        "date_interval": metrics(np.quantile(boot, [0.025, 0.975], axis=1).T),
        "p": metrics(p),
        "holm": metrics(holm(p)),
        "null_mean": metrics(null.mean(axis=1)),
    }


def tabulate(g, counts, files):
    totals = counts.sum(0)
    x = features(totals)
    n = counts[:, 0].diagonal(axis1=-2, axis2=-1)
    present = (n > 0).astype(int)
    raw_count, raw_later, common_dates, activity = score(
        g, np.stack([totals[1], totals[2], present.T @ present, np.broadcast_to(n.sum(0), x.shape[1:])])
    )
    out = {
        "n_files": len(files),
        "n_dates": len(counts),
        "n_calls": int(n.sum()),
        "n_birds": g.size,
        "n_paired": len(g.partners),
        "links": sum(map(len, g.partners.values())) // 2,
        "first": metrics(score(g, x, first=True)),
        "all_sexes": metrics(score(g, x, match_sex=False)),
        "odd_dates": metrics(score(g, features(counts[::2].sum(0)))),
        "even_dates": metrics(score(g, features(counts[1::2].sum(0)))),
        "controls": {
            "raw_close": raw_count,
            "raw_later": raw_later,
            "days_together": common_dates,
            "candidate_calls": activity,
        },
        "edge_counts": [(int(y.sum()) // 2) for y in totals[1:]],
        "mate_counts": [
            sum(int(y[i, j]) for i, j, _, _ in g.comparisons() if i < j) for y in totals[1:]
        ],
        "per_link": [],
        "leave_out": [],
    }
    for i, j, rivals, weight in g.comparisons():
        diff = x[:, i, j, None] - x[:, i, rivals]
        out["per_link"].append(
            {
                "indices": [i, j],
                "focal_weight": weight,
                "other_choices": len(rivals),
                "counts": totals[1:, i, j].tolist(),
                "score": metrics((0.5 + 0.5 * np.sign(diff)).mean(-1)),
                "rank": metrics(1 + (diff < 0).sum(-1) + 0.5 * (diff == 0).sum(-1)),
            }
        )
    for unit in g.units:
        reduced, keep = g.without(unit)
        out["leave_out"].append(
            {"indices": list(unit), "score": metrics(score(reduced, x[:, keep][:, :, keep]))}
        )
    for mode in ("guard", "cap", "opening", "adjacent"):
        est = score(g, features(by_day(g, files, mode).sum(0)))
        out[mode] = metrics(est) if mode != "adjacent" else est[0]
    return out


def main():
    files, groups = load()
    rng = np.random.default_rng(340)
    out = {"label_digest": LABEL_SHA, "draws": DRAWS, "bootstrap": BOOT}
    scores, nulls, boot, sizes = [], [], [], []
    for year in (*PRIMARY, 2021):
        g = groups[year]
        counts = by_day(g, files[year])
        est = score(g, features(counts.sum(0)))
        out[str(year)] = row = tabulate(g, counts, files[year])
        row["score"] = metrics(est)
        if year in PRIMARY:
            sims, rep = simulate(g, counts, rng)
            row.update(summary(est, sims, rep))
            scores.append(est)
            nulls.append(sims)
            boot.append(rep)
            sizes.append(len(g.partners))
    weighted = [np.average(a, axis=0, weights=sizes) for a in (scores, nulls, boot)]
    out["primary"] = pooled = summary(*weighted)
    pooled["meets_bar"] = {
        k: bool(
            pooled["holm"][k] < 0.05
            and pooled["score"][k] >= 0.65
            and all(out[str(y)]["score"][k] > 0.5 for y in PRIMARY)
        )
        for k in METRICS
    }
    for year in PRIMARY:
        print(year, out[str(year)]["score"])
    print(json.dumps(pooled, indent=2))
    (HERE / "results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
