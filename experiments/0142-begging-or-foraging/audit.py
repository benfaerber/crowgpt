"""Post-hoc matching against seasonal, equipment and site confounds."""

import json
import pickle
from collections import defaultdict
from datetime import date

import numpy as np
from begging import HERE, KEYS, OUT, features, head
from scipy.optimize import linear_sum_assignment
from scipy.stats import binomtest


def scored():
    data = features()
    ref = head()
    for key in ("raw", "loud", "quiet"):
        x = ref.score("begging", np.stack([r[key] for r in data]))
        for r, s in zip(data, x):
            r[key] = float(s)
    return data


def matches(rows, positive, days=0):
    # Match dates one-to-one within site and device. Resolve same-day cases
    # first, never use a date in both a positive and a negative pair elsewhere.
    g = defaultdict(list)
    for r in rows:
        if r[positive] or r["forage"]:
            k = (r["date"], r["site"], r["device"].replace(" ", ""))
            g[k, int(r[positive])].append(r)
    a, b = ([k for k, v in g if v == label] for label in (1, 0))

    def distance(i, j):
        gap = abs((date.fromisoformat(i[0]) - date.fromisoformat(j[0])).days)
        return gap if gap <= days and i[1:] == j[1:] else 1e6

    costs = np.array([[distance(i, j) for j in b] for i in a])
    seen = set()
    ans = []
    for i, j in sorted(zip(*linear_sum_assignment(costs)), key=lambda ij: costs[ij]):
        if costs[i, j] > days or a[i][0] in seen or b[j][0] in seen:
            continue
        seen.update([a[i][0], b[j][0]])
        ans.append((g[a[i], 1], g[b[j], 0]))
    return ans


def stats(pairs):
    out = {"pairs": len(pairs)}
    for key in KEYS:
        d = np.array(
            [
                np.mean([r[key] for r in a]) - np.mean([r[key] for r in b])
                for a, b in pairs
            ]
        )
        n = int(sum(d != 0))
        out[key] = {
            "wins": int(sum(d > 0)),
            "ties": int(sum(d == 0)),
            "mean": float(d.mean()) if len(d) else None,
            "p": binomtest(sum(d > 0), n).pvalue if n else None,
        }
    return out


def main():
    rows = scored()
    exact = matches(rows, "beg")
    qt = matches([r for r in rows if r["qt"]], "beg")
    results = {"exact": stats(exact), "named_exact": stats(qt)}
    for positive in ["beg", "fed"]:
        for d in [7, 14]:
            results[f"{positive}_{d}"] = stats(matches(rows, positive, d))
    # One file from each cell, independent of score, to suppress duplicate clips.
    results["first_only"] = stats(
        [
            ([min(a, key=lambda r: r["id"])], [min(b, key=lambda r: r["id"])])
            for a, b in exact
        ]
    )
    for k, v in results.items():
        print(k, v["pairs"], v["raw"], v["loud"]["wins"], v["quiet"]["wins"])
    (HERE / "audit.json").write_text(json.dumps(results, indent=2) + "\n")
    with (OUT / "scored.pkl").open("wb") as f:
        pickle.dump(rows, f)


if __name__ == "__main__":
    main()
