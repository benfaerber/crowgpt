"""Can two birds with the same recorded sex be distinguished across days?"""

import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0180-unseen-named-calls"))
sys.path.insert(0, str(HERE.parent / "0178-tempo-and-identity"))
from identity import F, match, save
from validation import series

KEYS = ["spectrum", "old", "background", "count"]


def matrix(rows, feat, k):
    return np.stack([np.atleast_1d(feat[r["id"]][k]) for r in rows])


def transfer(tr, te, feat):
    report = {}
    for sex in ("male", "female"):
        names = sorted({r["bird"] for r in te if r["sex"] == sex})
        for a, b in combinations(names, 2):
            train = [r for r in tr if r["bird"] in (a, b)]
            test = [r for r in te if r["bird"] in (a, b)]
            labels = []
            pred = []
            for date in sorted({r["date"] for r in test}):
                u = [r for r in train if r["date"] != date]
                v = [r for r in test if r["date"] == date]
                if (
                    min(
                        len({r["date"] for r in u if r["bird"] == bird})
                        for bird in (a, b)
                    )
                    < 2
                ):
                    continue
                labels.extend(r["bird"] == a for r in v)
                tmp = []
                for k in KEYS:
                    z = matrix(u + v, feat, k)
                    x = StandardScaler().fit(z[: len(u)]).transform(z)
                    model = LogisticRegression(
                        class_weight="balanced", C=0.1, max_iter=500
                    ).fit(x[: len(u)], [r["bird"] == a for r in u])
                    tmp.append(model.decision_function(x[len(u) :]))
                pred.extend(np.column_stack(tmp))
            if len(set(labels)) != 2:
                continue
            y = np.array(labels)
            good = 0.5 + 0.5 * np.sign(np.array(pred)) * (2 * y[:, None] - 1)
            report[a + " / " + b] = {
                "n": [int(y.sum()), int((~y).sum())],
                "accuracy": dict(
                    zip(KEYS, ((good[y].mean(0) + good[~y].mean(0)) / 2).tolist())
                ),
            }
    return {
        "pairs": report,
        "mean": {k: np.mean([q["accuracy"][k] for q in report.values()]) for k in KEYS},
    }


def permutation(rows, feat):
    # Each bird-date contributes one centroid. Shuffle entire sessions within sex.
    units = sorted({(r["sex"], r["bird"], r["date"]) for r in rows})
    names, label = np.unique([r[1] for r in units], return_inverse=True)
    other = np.not_equal.outer([r[2] for r in units], [r[2] for r in units])
    sex = np.array([r[0] for r in units])
    groups = [np.where(sex == s)[0] for s in np.unique(sex)]
    session = np.array(
        [[(r["bird"], r["date"]) == u[1:] for r in rows] for u in units], float
    )
    session /= session.sum(1, keepdims=True)
    norms = []
    for k in KEYS:
        x = session @ StandardScaler().fit_transform(matrix(rows, feat, k))
        norms.append(x @ x.T / x.shape[1])
    gram = np.stack(norms)
    pairs = [(i, j) for g in groups for i, j in combinations(np.unique(label[g]), 2)]

    def evaluate(y):
        # Leave out every example from the query day. Compare squared distances.
        onehot = np.eye(len(names))[y]
        count = other @ onehot
        # Inner products against leave-date-out sums, and their squared norms.
        held = (~other)[:, :, None] * onehot
        means = (onehot[None, :, :] - held) / np.maximum(1, count[:, None, :])
        sims = np.einsum("kij,ijb->kib", gram, means)
        sq = np.einsum("ijb,kijb->kib", means, gram[:, None] @ means)
        scores = 2 * sims - sq
        acc = []
        for i, j in pairs:
            valid = (count[:, i] > 0) & (count[:, j] > 0)
            d = np.sign(scores[:, :, i] - scores[:, :, j])
            if not all(np.any(valid & (y == v)) for v in (i, j)):
                continue
            acc.append(
                0.5
                + 0.25
                * (d[:, valid & (y == i)].mean(1) - d[:, valid & (y == j)].mean(1))
            )
        return np.mean(acc, 0)

    rng = np.random.default_rng(185)
    actual = evaluate(label)
    null = []
    for _ in range(999):
        z = label.copy()
        for g in groups:
            z[g] = rng.permutation(label[g])
        null.append(evaluate(z))
    return {
        "units": len(units),
        "birds": len(names),
        "scores": {
            k: {"accuracy": v, "null": np.mean(x), "p": (1 + sum(x >= v)) / 1000}
            for k, v, x in zip(KEYS, actual, np.array(null).T)
        },
    }


if __name__ == "__main__":
    a, b, feat = series()

    def site(r):
        return r["site"], r["device"]

    top = Counter(site(r) for r in a + b if r["bird"] not in F.PAIR).most_common(1)[0][
        0
    ]
    train, test = (
        [r for r in g if r["bird"] not in F.PAIR and site(r) == top] for g in (a, b)
    )
    rows = train + test
    scales = {k: np.maximum(1e-8, matrix(rows, feat, k).std(0)) for k in KEYS}
    out = {
        "train": len(train),
        "test": len(test),
        "transfer": transfer(train, test, feat),
        "matched": match(rows, feat, scales),
        "month": match(rows, feat, scales, 31),
        "loo": permutation(rows, feat),
    }
    save(HERE / "results.json", out)
    print(out["transfer"]["mean"], out["loo"])
    for key in ("matched", "month"):
        print(key, out[key]["queries"], out[key]["results"])
