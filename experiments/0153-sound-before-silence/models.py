"""Shared time, envelope and spectral models. The classifier sees no identities."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, summary
from measure import LEVEL


def blocks(time, features):
    # Value now, previous mean, signed and unsigned departure.
    def change(v):
        last = v[:, -1]
        ref = v[:, :-1].mean(1)
        return np.column_stack([last, ref, last - ref, abs(last - ref)])

    energy = features[:, :, : len(LEVEL)]
    spec = features[:, :, len(LEVEL) :]
    # Keep signed and absolute shifts. Include both preceding durations.
    env = np.column_stack([time, change(energy), energy[:, 0, :2], energy[:, -2, :2]])
    last, prior = spec[:, -1], spec[:, :-1].mean(1)
    return {
        "time": time,
        "envelope": env,
        "sound": np.column_stack([env, change(spec)]),
        "past": np.column_stack([env, prior]),
        "relative": np.column_stack([env, last - prior, abs(last - prior)]),
    }


def weights(who):
    n = Counter(who)
    return np.array([1 / n[x] for x in who])


def loss(y, p):
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return -np.log2(np.where(y, p, 1 - p))


def train_model(x, y, w, c):
    # Fixed-window durations are constant. Zero those columns before summing weighted moments.
    scale = StandardScaler().fit(x - np.min(x, axis=0), sample_weight=w)
    scale.mean_ += np.min(x, axis=0)
    model = LogisticRegression(C=c, max_iter=800)
    model.fit(np.clip(scale.transform(x), -5, 5), y, sample_weight=w)
    return scale, model


def predict(model, x):
    scale, lr = model
    return lr.predict_proba(np.clip(scale.transform(x), -5, 5))[:, 1]


def tune(x, y, who):
    # The 0138 split uses bit zero. Use different bits for penalty selection.
    fold = np.array([(int(k, 16) >> 1) % 3 for k in who])
    w = weights(who)
    options = [0.003, 0.03, 0.3, 3]
    scores = []
    for c in options:
        p = np.zeros(len(x))
        for k in range(3):
            a = fold != k
            p[~a] = predict(train_model(x[a], y[a], w[a], c), x[~a])
        scores.append(np.average(loss(y, p), weights=w))
    best = options[np.argmin(scores)]
    return train_model(x, y, w, best), best


def within(who, rid, ordinal, y, p):
    cells = defaultdict(list)
    for i, k in enumerate(zip(rid, ordinal)):
        if k[1] < 10:
            cells[k].append(i)
    groups = []
    v = []
    pairs = 0
    for idx in cells.values():
        a = p[idx][y[idx]]
        b = p[idx][~y[idx]]
        if len(a) and len(b):
            pairs += len(a) * len(b)
            v.append(0.5 + 0.5 * np.sign(a[:, None] - b).mean())
            groups.append(who[idx[0]])
    if not v:
        return {}
    return dict(cells=len(v), pairs=pairs, **summary(aggregate(groups, v), 0.5))


def stats(who, rid, k, y, pred, detail=False):
    w = weights(who)
    out = {
        "n": len(y),
        "files": len(set(rid)),
        "recordists": len(set(who)),
        "rate": np.average(y, weights=w),
    }
    losses = {key: loss(y, p) for key, p in pred.items()}
    out["models"] = {
        key: {
            "bits": np.average(losses[key], weights=w),
            "auc": roc_auc_score(y, p, sample_weight=w),
        }
        for key, p in pred.items()
    }
    effects = [
        ("time", "envelope"),
        ("envelope", "sound"),
        ("past", "sound"),
        ("envelope", "relative"),
        ("time", "sound"),
        ("envelope", "background"),
    ]
    out["gain"] = {
        f"{b}_over_{a}": summary(aggregate(who, losses[a] - losses[b]))
        for a, b in effects
        if a in pred and b in pred
    }
    if detail:
        out["within"] = {
            key: within(who, rid, k, y, p)
            for key, p in pred.items()
            if key in ("time", "envelope", "sound")
        }
        out["within"]["change"] = within(
            who, rid, k, y, pred["sound"] - pred["envelope"]
        )
    return out


def holm(values):
    largest = 0
    out = {}
    for i, (k, p) in enumerate(sorted(values.items(), key=lambda z: z[1])):
        largest = max(largest, min(1, (len(values) - i) * p))
        out[k] = largest
    return out


def overview(key, r):
    g = r["gain"]["sound_over_envelope"]
    print(
        key,
        r["n"],
        {m: round(v["auc"], 4) for m, v in r["models"].items()},
        "spectral",
        g,
        flush=True,
    )
