"""Can close calling distinguish observed neighbours and mates?"""

import json

import numpy as np
from perches import HERE, LATER, contest, maps, scans
from rooks import by_day, features, load


def main():
    files, groups = load()
    g = groups[2020]
    daily = by_day(g, files[2020])
    x = features(daily.sum(0))
    observed = scans(g)
    orders = maps(g)
    changes = [g.names.index(k) for k in LATER]
    stable = np.all(orders[:, changes] == changes, axis=1)
    assert len(orders) == len(np.unique(orders, axis=0)) == 96
    assert stable.sum() == 12
    rules = {
        "neighbor": {},
        "same_sex": {"same_sex": True},
        "stable": {"remove": changes},
        "exclude_isolate": {"remove": [g.names.index("Braad")]},
        "mate": {"mates": True},
        "mate_same_sex": {"mates": True, "same_sex": True},
        "mate_vs_thickest": {"mates": True, "strongest": True},
    }
    tests = {k: contest(g, observed, **kw) for k, kw in rules.items()}
    res = {
        "proximity_edges": int(np.count_nonzero(observed) // 2),
        "permutations": len(orders),
        "preserve_later": int(stable.sum()),
    }
    day_samples = np.random.default_rng(353).multinomial(
        len(daily), np.ones(len(daily)) / len(daily), size=10000
    )
    grouped = []
    for order in orders:
        grouped.append(x[:, order][:, :, order])
    boot = {k: [] for k in rules}
    for sample in np.array_split(day_samples, 40):
        z = features(np.tensordot(sample, daily, axes=1))
        for key, test in tests.items():
            boot[key].append(test(z))
    for key, test in tests.items():
        out = test.stats()
        scores = test(x)
        out["rank"] = scores.tolist()
        interval = np.quantile(np.vstack(boot[key]), [0.025, 0.975], axis=0).T
        out["date_interval"] = interval.tolist()
        if rules[key].get("mates"):
            out["line_width_rank"] = float(test(observed))
            out["width_tie_or_loss"] = int(
                (observed[test.focal, test.target] <= observed[test.focal, test.rival]).sum()
            )
        else:
            null = test(np.stack(grouped))
            out["as_high"] = np.sum(null >= scores - 1e-10, axis=0).tolist()
            out["as_high_preserve_later"] = np.sum(null[stable] >= scores - 1e-10, axis=0).tolist()
            out["null_mean"] = null.mean(0).tolist()
            if key == "neighbor":
                out["passed"] = bool(out["as_high"][0] / len(orders) <= 0.05 and interval[0, 0] > 0.5)
        res[key] = out
        print(key, out)
    # How much leverage could one binary tracing error have?
    sensitivity = []
    for i in range(g.size):
        for j in range(i):
            if j in g.partners.get(i, ()) or {i, j} == set(changes):
                continue
            perturbed = observed.copy()
            perturbed[i, j] = perturbed[j, i] = float(observed[i, j] == 0)
            sensitivity.append(
                [float(contest(g, perturbed, mates=mode)(x[0])) for mode in (False, True)]
            )
    res["one_edge_range"] = np.quantile(sensitivity, [0, 1], axis=0).T.tolist()
    print(res["one_edge_range"])
    (HERE / "results.json").write_text(json.dumps(res, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
