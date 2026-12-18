"""Test two transfer tasks against exact sitewise label permutations."""

import json

import numpy as np
from jays import (
    HERE,
    TASKS,
    aggregate,
    decisions,
    disjoint,
    exact,
    fit,
    permutations,
    read,
    summary,
)


def bootstrap(train, test, task, known, n=20000):
    rng = np.random.default_rng(371)
    sizes, ix = np.unique(train.house, return_inverse=True)
    h = len(sizes)
    z = len(np.unique(test.house))
    sites = aggregate(test, decisions(known, task)).mean(1)
    b = rng.multinomial(z, np.full(z, 1 / z), n) / z
    weights = rng.multinomial(h, np.full(h, 1 / h), n)[:, ix] / np.bincount(ix)[ix] / h
    refit = np.empty((n, z))
    for k, w in enumerate(weights):
        p = fit(train, test, task, weight=w)[0]
        refit[k] = aggregate(test, decisions(p, task)).mean(1)
    return {
        label: np.quantile(a, [0.025, 0.975]).tolist()
        for label, a in [
            ("fixed", b @ sites),
            ("refit", np.sum(b * refit, 1)),
            ("train_only", refit.mean(1)),
        ]
    }


def within(group, task):
    outputs = np.empty((len(group.house), 4, 1) if task == "raptor" else (len(group.house), 3, 3))
    for h in np.unique(group.house):
        keep = group.house == h
        outputs[keep] = fit(group.subset(~keep), group.subset(keep), task)[0]
    return summary(group, outputs, task)


def evaluate(train, test, task):
    pred, beta, bias = fit(train, test, task)
    result = summary(test, pred, task)
    result.update(exact(permutations(pred, task, test.house)))
    result.update(
        {
            "beta": beta.tolist(),
            "intercept": bias.tolist(),
            "interval": bootstrap(train, test, task, pred),
        }
    )
    result["checks"] = {
        key: summary(test, fit(train, test, task, key)[0], task)
        for key in ("during", "after", "sum", "presence", "structure", "measured")
    }
    result["reverse"] = summary(train, fit(test, train, task)[0], task)
    return result


if __name__ == "__main__":
    data = read()
    train, test = disjoint(data)
    stats = {task: evaluate(train, test, task) for task in TASKS}
    previous = 0
    for n, s in zip((2, 1), sorted(stats.values(), key=lambda item: item["p"])):
        previous = max(previous, min(1.0, n * s["p"]))
        s["holm"] = previous
        s["pass"] = s["mean"] >= 0.65 and previous <= 0.05 and s["interval"]["fixed"][0] > 0.5
    for task, row in stats.items():
        row["within"] = {k: within(data[k], task) for k in data}
        print(task, {k: v for k, v in row.items() if k not in ("beta", "checks", "within", "reverse")})
        print("Other rules", {k: v["mean"] for k, v in row["checks"].items()})
        print(
            "Within", {k: v["mean"] for k, v in row["within"].items()}, "reverse", row["reverse"]["mean"]
        )
    stats["sample"] = {"acoustic": data["A"].counts(), "train": train.counts(), "visual": test.counts()}
    (HERE / "results.json").write_text(json.dumps(stats, indent=2, allow_nan=False) + "\n")
