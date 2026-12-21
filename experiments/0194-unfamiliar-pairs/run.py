"""Test whether adding spectrum changes helps on a completely different pair."""

import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0188-solo-or-duet"))
from duet import F, both, candidates, extra_solos, save, setup


def describe(row):
    y = F.load(row)
    env = F.detect(F.power(y))[0]
    v = [s for s in candidates(env) if s[1] - s[0] >= 9]
    n = len(v)
    d = len(y) / 16000
    core = [np.log(d), np.log1p(n)]
    if n < 2:
        return [*core, 0, 0, 0, 0, 0, 0]
    x = np.array(both(y, [[s] for s in v]))
    level = np.array([env[a:b].max() for a, b in v])
    k = np.arange(2, n - 1)
    split = 0.0
    if len(k):
        u = np.cumsum(x - x.mean(0), axis=0)[k - 1]
        split = np.max(np.linalg.norm(u, axis=1) / np.sqrt(k * (n - k)))
    return [
        *core,
        level.std(),
        max(abs(np.diff(level))),
        np.log1p(max(np.diff([a for a, b in v]))),
        np.linalg.norm(x.std(0)),
        np.linalg.norm(np.diff(x, axis=0), axis=1).max(),
        split,
    ]


def dataset():
    a, b, _, _ = setup()
    c, d, _, _ = setup(True)
    pairs = sorted({tuple(r["birds"]) for r in a + c})
    lookup = {name: p for p in pairs for name in p}
    assert len(lookup) == 2 * len(pairs)
    src = {r["id"]: r for r in list(F.solo()) + list(extra_solos()) + a + c}
    rows = a + c + b + d
    for r in rows:
        r["pair"] = tuple(r["birds"]) if "birds" in r else lookup[r["bird"]]
    x = []
    with F.Run("0194 novel pairs", ["spectra"]).stage("spectra") as stage:
        for i, r in enumerate(rows, 1):
            x.append(describe(src[r["id"]]))
            if i % 20 == 0 or i == len(rows):
                stage.update(i, len(rows))
    return rows, pairs, np.array(x)


def metrics(y, s, matched):
    m = matched
    wins = [0.5 + 0.5 * np.sign(s[i] - s[j]) for i, j in m]
    return {
        "auc": roc_auc_score(y, s),
        "bal": balanced_accuracy_score(y, s > 0),
        "tp": int(sum((s > 0) & y)),
        "fp": int(sum((s > 0) & ~y)),
        "matched": float(np.mean(wins)) if wins else None,
    }


def main():
    rows, pairs, x = dataset()
    y = np.array(["birds" in r for r in rows])
    sets = {
        "recording": slice(None, 5),
        "timbre": slice(5, None),
        "combined": slice(None),
    }
    out = {}
    for p in pairs:
        test = np.array([i for i, r in enumerate(rows) if r["pair"] == p])
        days = {rows[i]["date"] for i in test}
        tr = np.array(
            [i for i, r in enumerate(rows) if r["pair"] != p and r["date"] not in days]
        )
        m = [
            (i, j)
            for i, u in enumerate(test)
            if y[u]
            for j, v in enumerate(test)
            if not y[v]
            and x[u, 1] == x[v, 1]
            and abs(x[u, 0] - x[v, 0]) <= np.log(1.5)
            and all(rows[u][k] == rows[v][k] for k in ["site", "device"])
        ]
        item = {
            "train": len(tr),
            "days": len(days),
            "duets": int(y[test].sum()),
            "solos": int((~y[test]).sum()),
            "matched": len(m),
        }
        for name, cols in sets.items():
            z = x[:, cols]
            model = make_pipeline(
                StandardScaler(),
                LogisticRegression(C=0.1, class_weight="balanced", max_iter=500),
            )
            s = model.fit(z[tr], y[tr]).decision_function(z[test])
            item[name] = metrics(y[test], s, m)
        print(p, item, flush=True)
        out[" / ".join(p)] = item
    out["mean"] = {
        k: {t: np.mean([v[k][t] for v in out.values()]) for t in ["auc", "bal"]}
        for k in sets
    }
    print(out["mean"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
