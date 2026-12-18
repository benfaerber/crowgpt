"""Post-plan timing retrieval checks including group names."""

import json

import numpy as np
from choruses import HERE, group_graph
from rooks import by_day, features, load, score


def stats(g, m):
    a = features(m)[..., 0, :, :]
    rank = score(g, a)
    # Any ties for top are failures, including silent individuals.
    b = a.copy()
    i = np.arange(g.size)
    b[..., i, i] = -np.inf
    top = b == b.max(-1, keepdims=True)
    mate = np.zeros((g.size, g.size), bool)
    for k, s in g.partners.items():
        mate[k, list(s)] = True
    hits = (top & mate).any(-1) & (top.sum(-1) == 1)
    return rank, hits


def main():
    files, groups = load()
    rng = np.random.default_rng(3601)
    out = {}
    years = [2020, 2022]
    combined = {}
    for y in years:
        g = groups[y]
        d = by_day(g, files[y])
        p = np.stack(
            [
                group_graph(g, {k: m for k, m in files[y].items() if k[:8] == day})
                for day in sorted({s[:8] for s in files[y]})
            ]
        )
        assert np.all(p.sum(0) == group_graph(g, files[y]))
        boots = rng.multinomial(len(d), np.ones(len(d)) / len(d), size=10000)
        perms = g.relabel(rng, 99999)
        rows = {}
        hits = []
        for key, counts in [("individual", d), ("groups", p), ("combined", p + d)]:
            m = counts.sum(0)
            r, h = stats(g, m)
            hits.append(h)
            null = score(g, features(m)[0], perms)
            reps = []
            for w in np.array_split(boots, 40):
                rank, top = stats(g, np.tensordot(w, counts, axes=1))
                reps.append(np.column_stack([rank, top.sum(1)]))
            draws = np.vstack(reps)
            without, first = stats(g, m[None, :, :, :] - counts)
            rows[key] = {
                "rank": float(r),
                "top": int(h.sum()),
                "p": (1 + int((null >= r - 1e-10).sum())) / 100000,
                "rank_dates": np.quantile(draws[:, 0], [0.025, 0.975]).tolist(),
                "top_dates": np.quantile(draws[:, 1], [0.025, 0.975]).tolist(),
                "delete_day_rank": [float(without.min()), float(without.max())],
                "delete_day_top": [int(first.sum(1).min()), int(first.sum(1).max())],
            }
            v = combined.setdefault(key, [])
            n = len(g.partners)
            v.append([n * r, h.sum(), n * null, n * draws[:, 0], draws[:, 1]])
        rows["right_in_both_separately"] = int((hits[0] & hits[1]).sum())
        out[str(y)] = rows
    out["pooled"] = {}
    n = sum(len(groups[y].partners) for y in years)
    for key, v in combined.items():
        r, h, null, ranks, tops = map(sum, zip(*v))
        out["pooled"][key] = {
            "rank": float(r / n),
            "top": int(h),
            "p": (1 + int((null >= r - 1e-10).sum())) / 100000,
            "rank_dates": np.quantile(ranks / n, [0.025, 0.975]).tolist(),
            "top_dates": np.quantile(tops, [0.025, 0.975]).tolist(),
        }
    print(out["pooled"])
    (HERE / "triangulate.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
