"""Compare forward predictions with and without the last interval."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
import json
import pickle

import numpy as np
from endings import aggregate, summary
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from stream import ALL, BASE, HERE, LABELS, OUT


def matrix(rows):
    who, rid, _frame, x, y = zip(*rows)
    return np.array(who), np.array(rid), np.array(x, float), np.array(y, int)


def weights(who):
    counts = Counter(who)
    return np.array([1 / counts[v] for v in who])


def fit(train):
    who, _, x, y = matrix(train)
    w = weights(who)
    models = {}
    for name, k in [("base", len(BASE)), ("full", len(ALL))]:
        m = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
        models[name] = m.fit(x[:, :k], y[:, 0], logisticregression__sample_weight=w)
    return models, np.average(y[:, 0], weights=w)


def within(who, rid, x, y, p):
    cells = defaultdict(list)
    for i, k in enumerate(zip(rid, x[:, 0])):
        if k[1] < 10:
            cells[k].append(i)
    groups = []
    values = []
    for idx in cells.values():
        if y[idx].min() == y[idx].max():
            continue
        a, b = p[idx][y[idx] == 1], p[idx][y[idx] == 0]
        values.append(0.5 + 0.5 * np.sign(a[:, None] - b).mean())
        groups.append(who[idx[0]])
    return dict(cells=len(values), **summary(aggregate(groups, values), 0.5))


def loss(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log2(p) + (1 - y) * np.log2(1 - p))


def evaluate(rows, models, prior):
    who, rid, x, labels = matrix(rows)
    w = weights(who)
    pred = {
        k: m.predict_proba(x[:, : m.n_features_in_])[:, 1] for k, m in models.items()
    }
    result = {"n": len(rows), "files": len(set(rid)), "recordists": len(set(who))}
    gap = x[:, 9]
    for j, key in enumerate(LABELS):
        y = labels[:, j]
        out = {
            "rate": np.average(y, weights=w),
            "prior_loss": np.average(loss(y, prior), weights=w),
            "slowdown": within(who, rid, x, y, gap),
        }
        for name, p in pred.items():
            out[name] = {
                "auc": roc_auc_score(y, p, sample_weight=w),
                "bits": np.average(loss(y, p), weights=w),
                "brier": np.average((p - y) ** 2, weights=w),
            }
        out["gain"] = summary(
            aggregate(who, loss(y, pred["base"]) - loss(y, pred["full"]))
        )
        if j == 0:
            out["by_change"] = {}
            for label, mask in [
                ("faster", gap <= -5),
                ("steady", np.abs(gap) < 5),
                ("slower", gap >= 5),
            ]:
                out["by_change"][label] = {
                    "rows": int(sum(mask)),
                    "rate": np.average(y[mask], weights=w[mask]),
                }
            out["within_full"] = within(who, rid, x, y, pred["full"])
        result[key] = out
    return result


def main():
    checked, groups = pickle.load((OUT / "candidates.pkl").open("rb"))
    train = groups.pop("train")
    models, prior = fit(train)
    result = {"prefix_tests": checked, "prior": prior, "train": len(train)}
    for name, rows in groups.items():
        result[name] = evaluate(rows, models, prior)
        s = result[name]["pause"]
        print(
            name,
            round(s["rate"], 3),
            round(s["base"]["auc"], 3),
            round(s["full"]["auc"], 3),
            s["gain"]["mean"],
            s["slowdown"]["mean"],
            flush=True,
        )
    main = result["test"]["pause"]
    tests = sorted((main[key]["p"], key) for key in ("gain", "slowdown"))
    result["holm"] = {k: min(1, max(2 * tests[0][0], p)) for p, k in tests}
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    with (OUT / "forecast.pkl").open("wb") as f:
        pickle.dump(models, f)


if __name__ == "__main__":
    main()
