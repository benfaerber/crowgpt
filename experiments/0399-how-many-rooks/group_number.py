"""Estimate how many distinct birds the observer listed in a marked interval."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0398-new-combinations")]
import rook_sets as rs  # isort: skip

import numpy as np
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

MODES = ("two", "length", "mixed", "alone", "no_length", "supplied")


def dataset(folder):
    out = []
    for year in (2020, 2022):
        x = rs.read(folder, year)
        row = {k: x[k] for k in ("day", "size", "length", "year")}
        for k in ("mixed", "alone", "names"):
            # All real probabilities beat padding. There are at least seven choices.
            row[k] = np.pad(
                x[k], [(0, 0), (0, 15 - x[k].shape[1])], constant_values=0 if k == "names" else -1
            )
        out.append(row)
    return {k: np.concatenate([d[k] for d in out]) for k in out[0]}


def features(d, mode):
    design = [d["year"] == 2022]
    if mode != "no_length":
        design.append(np.log(d["length"]))
    if mode != "length":
        z = d["alone" if mode == "alone" else "mixed"]
        v = logit(np.clip(np.sort(z, axis=1)[:, -6:][:, ::-1].astype(float), 1e-6, 1 - 1e-6))
        design.extend([v, -np.diff(v, axis=1)])
    return np.column_stack(design)


def sizes(prob, limit):
    p = np.minimum.accumulate(prob, axis=1)
    p[np.arange(3, p.shape[1] + 3)[None, :] > limit[:, None]] = 0
    mass = -np.diff(p, axis=1, prepend=1.0, append=0.0)
    assert (mass >= 0).all() and np.allclose(mass.sum(1), 1)
    return mass.argmax(1) + 2


def predict(train, test, mode):
    n = len(test["day"])
    if mode == "two":
        return np.full(n, 2)
    if mode == "supplied":
        return test["size"].copy()
    scale = StandardScaler()
    x = scale.fit_transform(features(train, mode))
    z = scale.transform(features(test, mode))
    probs = []
    for k in range(3, 1 + int(train["size"].max())):
        y = train["size"] >= k
        if len(np.unique(y)) == 1:
            probs.append(np.full(n, y[0]))
        else:
            clf = LogisticRegression(C=1.0, max_iter=2000, tol=1e-8).fit(x, y)
            probs.append(clf.predict_proba(z)[:, 1])
    return sizes(np.column_stack(probs), np.where(test["year"] == 2020, 15, 7))


def score(test, mode, predicted):
    ranking = test["alone" if mode == "alone" else "mixed"]
    truth = test["names"].astype(bool)
    n = test["size"]
    guess = rs.choose(ranking, predicted)
    assert np.all(ranking[guess] >= 0)
    exact = (guess == truth).all(1)
    common = (guess & truth).sum(1)
    return {"pred": predicted, "n": n, "right": exact, "common": common}


def describe(score, days, mask):
    sub = days[mask]
    y = score["n"][mask]
    z = score["pred"][mask]
    exact = score["right"][mask]
    hits = score["common"][mask]
    c = np.zeros((max(2, y.max(), z.max()) - 1,) * 2, int)
    np.add.at(c, (y - 2, z - 2), 1)
    big = y > 2
    return {
        "n": len(y),
        "exact": int(exact.sum()),
        "pooled": float(exact.mean()),
        "by_day": float(np.mean([exact[sub == d].mean() for d in np.unique(sub)])),
        "size_correct": int((y == z).sum()),
        "confusion": c.tolist(),
        "balanced": float(0.5 * ((z[big] > 2).mean() + (z[~big] == 2).mean())),
        "large_n": int(big.sum()),
        "large_exact": int(exact[big].sum()),
        "precision": float(hits.sum() / z.sum()),
        "recall": float(hits.sum() / y.sum()),
    }


def contrast(test, scores, other, draws):
    days = test["day"]
    x = scores["mixed"]["right"].astype(float) - scores[other]["right"]
    group = np.unique(days)
    v = np.array([x[days == d].mean() for d in group])
    ci = np.quantile(draws @ v, [0.025, 0.975])
    diffs = [float(v[np.char.startswith(group, y)].mean()) for y in ("2020", "2022")]
    return {
        "gain": float(v.mean()),
        "interval": ci.tolist(),
        "colonies": diffs,
        "daily": v.tolist(),
        "positive": int((v > 0).sum()),
        "passes": bool(v.mean() >= 0.05 and ci[0] > 0 and min(diffs) > 0),
    }


def evaluate(train, test):
    days = test["day"]
    assert not set(train["day"]) & set(days)
    scores = {m: score(test, m, predict(train, test, m)) for m in MODES}
    for k in ("two", "length", "mixed", "no_length"):
        assert np.all(scores[k]["right"] <= scores["supplied"]["right"])
    result = {"train_n": len(train["day"]), "days": len(np.unique(days))}
    for label, mask in [
        ("A", test["year"] == 2020),
        ("B", test["year"] == 2022),
        ("all", np.ones(len(days), bool)),
    ]:
        result[label] = {k: describe(v, days, mask) for k, v in scores.items()}
    rng = np.random.default_rng(399)
    blocks = []
    for year in (2020, 2022):
        n = len(np.unique(days[test["year"] == year]))
        blocks.append(rng.multinomial(n, np.ones(n) / n, 20000))
    draws = np.column_stack(blocks) / len(np.unique(days))
    result["contrasts"] = {k: contrast(test, scores, k, draws) for k in ("length", "two")}
    result["passes"] = (
        all(x["passes"] for x in result["contrasts"].values())
        and result["all"]["mixed"]["large_exact"] >= result["all"]["length"]["large_exact"]
    )
    return result
