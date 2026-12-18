"""Post-score checks of simpler rules, unseen raptors and single trials."""

import json

import numpy as np
from jays import (
    HERE,
    SPECIES,
    aggregate,
    decisions,
    disjoint,
    features,
    fit,
    house_weights,
    read,
    score,
    summary,
)


def omit_one(train, test):
    """Train without each predator. Score only that species against the comparison."""
    weights = house_weights(train.house)
    left = []
    rows = []
    for i in range(3):
        keep = [j for j in range(4) if j != i]
        z = features(train, "raptor", "total")[:, keep]
        z -= z.mean(1, keepdims=True)
        a = (z * np.sqrt(weights[:, None, None] / 3)).reshape(-1, 4)
        y = (np.array([[1.0, 1.0, -2.0]]) * np.sqrt(weights[:, None] / 3) / 3).ravel()
        penalty = 0.25 * np.diag((a * a).sum(0))
        b = np.linalg.solve(a.T @ a + penalty, a.T @ y)
        v = features(test, "raptor", "total")
        change = (v[:, i] - v[:, 3]) @ b
        left.append(score(change))
        rows.append({"excluded": SPECIES[i], "weights": b.tolist()})
    s = aggregate(test, np.stack(left, 1))
    return {
        "score": float(s.mean()),
        "by_raptor": s.mean(0).tolist(),
        "sites": s.mean(1).tolist(),
        "models": rows,
    }


def threshold(train, test):
    fitted = fit(train, train, "raptor")[0][..., 0]
    threshold = float(0.5 * house_weights(train.house) @ (fitted[:, :3].mean(1) + fitted[:, 3]))
    preds = fit(train, test, "raptor")[0][..., 0]
    tp = score(preds[:, :3] - threshold)
    tn = score(threshold - preds[:, 3:])
    pos = aggregate(test, tp)
    neg = aggregate(test, tn)
    return {
        "threshold": threshold,
        "true_raptor": float(tp.sum()),
        "raptor": int(tp.size),
        "true_comparison": float(tn.sum()),
        "comparison": int(tn.size),
        "sensitivity": float(pos.mean()),
        "specificity": float(neg.mean()),
        "balanced": float((pos.mean() + neg.mean()) / 2),
        "per_species": pos.mean(0).tolist(),
    }


def score_rules(train, test):
    p = fit(train, test, "raptor")[0]
    full = aggregate(test, decisions(p, "raptor")).mean(1)
    x = features(test, "raptor", "total")
    by_component = {}
    for j, name in enumerate(("wah_during", "wek_during", "wah_after", "wek_after")):
        sel = x[:, :, j, None]
        v = summary(test, sel, "raptor")
        v["diff_to_full"] = (np.array(v["sites"]) - full).tolist()
        by_component[name] = v
    subsets = {}
    for state in ("MT", "WA"):
        rows = train.subset(np.array([k[1] == state for k in train.keys]))
        sub = fit(rows, test, "raptor")[0]
        subsets[state] = {"training": rows.counts(), **summary(test, sub, "raptor")}
    drops = []
    for site in np.unique(train.house):
        s = fit(train.subset(train.house != site), test, "raptor")[0]
        drops.append(summary(test, s, "raptor")["mean"])
    point = p[..., 0]
    idx = np.isclose(point.min(1, keepdims=True), point, rtol=0, atol=1e-12)
    correct = idx[:, 3] / idx.sum(1)
    # One site identifier differs between the two source tables. Exclude both possibilities here.
    a = train.subset(train.house != 3)
    v = test.subset(test.house != 21)
    careful = summary(v, fit(a, v, "raptor")[0], "raptor")
    return {
        "exclude_ambiguous_codes": careful,
        "one_at_a_time": by_component,
        "train_state": subsets,
        "drop_training_site": drops,
        "drop_test_site": [float(np.delete(full, i).mean()) for i in range(len(full))],
        "comparison_lowest": {
            "hits": float(correct.sum()),
            "site_mean": float(aggregate(test, correct).mean()),
        },
        "hold_out_raptor": omit_one(train, test),
        "absolute_cutoff": threshold(train, test),
    }


if __name__ == "__main__":
    train, test = disjoint(read())
    out = score_rules(train, test)
    for k, v in out.items():
        if k in ("train_state", "one_at_a_time"):
            print(k, {name: row["mean"] for name, row in v.items()})
        else:
            print(k, v)
    (HERE / "checks.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
