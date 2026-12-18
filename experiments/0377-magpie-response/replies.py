"""A response time is censored only at the end of the observed period."""

import os
from pathlib import Path

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-magpie-chatter-response"

import csv
import hashlib
import io

import numpy as np

HASH = "0e66176d2f770be0031f6feda7a3fa1f138c99eff7b1ed0aa8bf6432e5140138"
TIMES = [5, 10, 15, 30, 60, 120, 180]


def load():
    buf = (SOURCE / "first.csv").read_bytes()
    if hashlib.sha256(buf).hexdigest() != HASH:
        raise ValueError("Check the playback table")
    f = io.StringIO(buf.decode("cp1252"))
    for _ in range(12):
        next(f)
    rows = list(csv.DictReader(f))
    assert len(rows) == len({v["Trial"] for v in rows}) == 77
    assert len({v["Replicate"] for v in rows}) == 77
    for r in rows:
        assert int(r["nAllchat"]) == int(r["nSinChatter"]) + int(r["nChatOv"])
        lat = [float(r[k]) for k in ("latChat1", "latOvchatSeq") if r[k] != "NA"]
        assert (not lat) == (r["latanyChat"] == "NA") == (int(r["nAllchat"]) == 0)
        if lat:
            assert 0 <= min(lat) == float(r["latanyChat"]) <= 180
    d = {
        "time": np.array([float(v["latanyChat"]) if v["latanyChat"] != "NA" else np.inf for v in rows]),
        "dist": np.sqrt([float(v["StartDistclosest"]) for v in rows]),
        "date": np.array([v["Date"] for v in rows]),
        "label": np.array([v["Treatment"] for v in rows]),
        "origin": np.array([v["PBorigin"] for v in rows]),
        "merged": np.array([v["PBorigin"].removeprefix("22-") for v in rows]),
    }
    assert np.array_equal(np.unique(d["label"], return_counts=True)[1], [25, 26, 26])
    assert np.array_equal(
        np.unique(d["label"][np.isfinite(d["time"])], return_counts=True)[1], [18, 20, 20]
    )
    assert len(set(d["date"])) == 17
    return d


def gained(t, horizon=60):
    return horizon - np.minimum(t, horizon)


def dummy(x):
    return (x[:, None] == np.unique(x)[None, :]).astype(float)


def projection(x, *keys):
    z = np.column_stack([x, *map(dummy, keys)])
    return np.eye(len(x)) - z @ np.linalg.pinv(z)


def refit(p, t, y):
    """Coefficient of t after projecting out nuisance columns. Supports batches."""
    r = t.astype(float) @ p
    den = (r * r).sum(-1)
    if not (den > 1e-10).all():
        raise ValueError("No within-stratum treatment variation")
    return (r / np.expand_dims(den, -1)) @ y


def randomize(z, groups, rng, n):
    out = np.zeros((n, len(z)))
    for s in np.unique(groups):
        ids = np.flatnonzero(groups == s)
        order = rng.random((n, len(ids))).argsort(axis=1)
        out[:, ids] = z[ids][order]
    return out


def weighted(z, y, x, day, w):
    """Absorb date-specific intercepts under each vector of cluster counts."""
    blocks = dummy(day)
    present = w @ blocks

    def center(v):
        mean = ((w * v) @ blocks) / np.maximum(1, present)
        return v - mean @ blocks.T

    a, b, c = center(z), center(y), center(x)
    vx = (w * c * c).sum(1)
    # If distance is constant within day its column contributes no information.
    coef = np.divide((w * c * a).sum(1), vx, out=np.zeros(len(w)), where=vx > 1e-12)
    residual = a - coef[:, None] * c
    den = (w * residual * residual).sum(1)
    num = (w * residual * b).sum(1)
    return np.divide(num, den, out=np.full(len(w), np.nan), where=den > 1e-10)


def bootstrap(d, label, rng, n=20000):
    k = dummy(d[label])
    groups = k.shape[1]
    w = rng.multinomial(groups, np.ones(groups) / groups, size=n) @ k.T
    values = weighted((d["label"] == "A").astype(float), gained(d["time"]), d["dist"], d["date"], w)
    return {
        "clusters": groups,
        "valid": int(np.isfinite(values).sum()),
        "ci": np.nanquantile(values, [0.025, 0.975]).tolist(),
    }


def report(d):
    t = d["time"]
    n = len(t)
    return {
        "trials": n,
        "responders": int(np.isfinite(t).sum()),
        "mean_of_replies": float(np.mean(t[np.isfinite(t)])),
        "mean_gain": float(gained(t).mean()),
        "replies": {k: int((t <= k).sum()) for k in TIMES},
    }


def effect(d, horizon=60, keys=("date",)):
    z = d["label"] == "A"
    y = gained(d["time"], horizon)
    matrix = projection(d["dist"], *(d[k] for k in keys))
    return {"raw": float(y[z].mean() - y[~z].mean()), "adjusted": float(refit(matrix, z, y))}


def subset(d, mask):
    return {k: v[mask] for k, v in d.items()}
