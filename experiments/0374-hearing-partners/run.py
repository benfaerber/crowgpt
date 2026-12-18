from candidates import HERE, np  # isort: skip

import json

from graphs import compare, matrices
from rooks import load
from twotimes import YEARS, args


def interval(x):
    return np.quantile(x, [0.025, 0.975], method="inverted_cdf").tolist()


def uncertainty(r):
    scores, null, new, old = r
    n = scores["combined"]["first"]
    return {
        "first": n,
        "baseline": scores["baseline"]["first"],
        "shuffled_mean": float(null.mean()),
        "p": float((1 + (null >= n).sum()) / (len(null) + 1)),
        "first_ci": interval(new),
        "baseline_ci": interval(old),
        "change_ci": interval(new - old),
    }


def main():
    batch = args()
    rng = np.random.default_rng(374)
    files, groups = load()
    results = {}
    all_scores = []
    for y, tag in zip(YEARS, ("A", "B"), strict=True):
        details, networks = matrices(batch, groups[y], y, files[y])
        r = compare(groups[y], networks, rng)
        all_scores.append(r)
        results[tag] = {"evidence": details, "graphs": r[0], "check": uncertainty(r)}
        print(tag, results[tag])
    focal = [len(groups[y].partners) for y in YEARS]
    pooled = {}
    for key in all_scores[0][0]:
        if key == "leave_one_out":
            continue
        parts = [r[0][key] for r in all_scores]
        pooled[key] = {
            "first": sum(p["first"] for p in parts),
            "rank": float(np.average([p["rank"] for p in parts], weights=focal)),
            "ordering": float(
                np.average(
                    [p["ordering"] for p in parts], weights=[p["birds_with_comparisons"] for p in parts]
                )
            ),
        }
    results["pooled"] = {
        "graphs": pooled,
        "check": uncertainty([pooled] + [sum(r[k] for r in all_scores) for k in range(1, 4)]),
    }
    print("all", results["pooled"])
    path = HERE / ("results.json" if batch.dev else "additional.json")
    path.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
