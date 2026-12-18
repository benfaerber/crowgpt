import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0474-two-maps-one-rule"))
import map_check as mc  # isort: skip

sys.path.insert(0, str(HERE.parent / "0472-what-carried-over"))
import transfer as tr  # isort: skip

from dataclasses import dataclass

from scipy.optimize import minimize
from scipy.sparse import csr_matrix
from scipy.special import expit


@dataclass
class Cases:
    bird: np.ndarray
    box: np.ndarray
    date: np.ndarray
    goal: np.ndarray
    age: np.ndarray
    n: np.ndarray
    w: np.ndarray
    sound: np.ndarray


def inputs():
    a = ll.cached()
    age = tr.last_offered(a)
    _, _, corrected, ix = mc.studies()
    dist = mc.sound(corrected.sum(0))[0]
    return a, age, dist[np.ix_(ix, ix)]


def cases(a, last, dist, first=False, final=True):
    q = np.flatnonzero((a["index"] == 0) & ~a["disputed"])
    if final:
        q = q[a["last"][q]]
    ok = a["keep"].copy()
    if first:
        ok &= a["first"]
    n = a["session"].max() + 1
    ids = a["session"] * 11 + a["call"]
    z = a["session"][q]

    def count(s):
        return np.bincount(ids[s], minlength=n * 11).reshape(-1, 11)[z]

    d = a["day"][q]
    age = np.where(last[z] >= 0, d[:, None] - last[z], 0)
    assert age.min() >= 0
    return Cases(
        a["bird"][q],
        ll.group(a["box"][q]),
        d,
        a["goal"][q],
        age,
        count(ok),
        count(ok & (a["peck"] == 0)),
        dist,
    )


def recency(age):
    return np.eye(7)[np.digitize(age, [1, 2, 3, 4, 6, 11])][:, :, 1:]


def features(c):
    t = c.goal[:, None]
    k = c.age.shape[1]
    v = np.broadcast_to(np.arange(k), c.age.shape)
    d = c.sound / np.std(c.sound[~np.eye(k, dtype=bool)])
    fam = np.array(ll.FAMILY)
    same = fam[:, None] == fam[None, :]
    rel = np.where(
        (same & ~np.eye(k, dtype=bool))[None, :, :] & (c.age[:, None, :] > 0), c.age[:, None, :], 100000
    )
    r = rel.min(axis=2)
    return {
        "F": np.eye(k)[v],
        "T": np.eye(k * k)[k * t + v],
        "S": d[t, v, None],
        "G": same[t, v, None].astype(float),
        "H": recency(c.age),
        "Y": (c.age == 1)[:, :, None].astype(float),
        "R": recency(np.where(r == 100000, 0, r)),
    }


@dataclass
class Contrasts:
    session: np.ndarray
    left: np.ndarray
    right: np.ndarray
    wins: np.ndarray
    n: np.ndarray
    weight: np.ndarray


def pairs(c):
    yes = c.w
    no = c.n - c.w
    w = yes[:, :, None] * no[:, None, :]
    total = w + w.transpose(0, 2, 1)
    foil = np.arange(yes.shape[1]) != c.goal[:, None]
    t, i, j = np.nonzero(np.triu(total * foil[:, :, None] * foil[:, None, :], 1))
    n = total[t, i, j]
    # Each yardstick is a uniformly drawn day within a listener.
    day_n = np.bincount(t, weights=n, minlength=len(yes))
    per_bird = np.bincount(c.bird, weights=day_n > 0)
    weight = n / day_n[t] / per_bird[c.bird[t]]
    return Contrasts(t, i, j, w[t, i, j], n, weight)


def design(x, p):
    return csr_matrix(x[p.session, p.left] - x[p.session, p.right])


def train(x, y, w):
    def fg(b):
        s = x @ b
        loss = w @ (np.logaddexp(0.0, s) - y * s) + b @ b
        return loss, x.T @ (w * (expit(s) - y)) + 2 * b

    r = minimize(
        fg,
        np.zeros(x.shape[1]),
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-12, "gtol": 1.0e-7, "maxiter": 500, "maxcor": 30},
    )
    if not r.success:
        raise RuntimeError(r.message)
    return r.x


def held(c, p, x, unit="bird"):
    group = getattr(c, unit)
    held = group[p.session]
    out = np.zeros(len(held))
    for k in np.unique(held):
        m = held != k
        w = p.weight[m].copy()
        w *= 100 * len(np.unique(p.session[m])) / w.sum()
        b = train(x[m], p.wins[m] / p.n[m], w)
        out[~m] = x[~m] @ b
    return out


def report(c, p, s):
    t = p.session
    y = p.wins / p.n
    bit = (np.logaddexp(0.0, s) - y * s) / np.log(2)
    rank = 0.5 + np.sign(np.round(s, 10)) * (y - 0.5)
    b = c.bird[t]

    def agg(v):
        return np.bincount(b, weights=v * p.weight) / np.bincount(b, weights=p.weight)

    return {
        "bits": float(agg(bit).mean()),
        "rank": float(agg(rank).mean()),
        "per_listener_bits": agg(bit).tolist(),
        "per_listener_rank": agg(rank).tolist(),
    }


def difference(a, b):
    out = {}
    boot = np.random.default_rng(476).integers(0, 12, size=(20000, 12))
    for key, sign in (("bits", 1), ("rank", -1)):
        v = sign * (np.array(a["per_listener_" + key]) - b["per_listener_" + key])
        out[key] = {
            "positive": int((v > 0).sum()),
            "gain": float(v.mean()),
            "limits": np.quantile(v[boot].mean(1), [0.025, 0.975]).tolist(),
        }
    return out


MODELS = {
    "foil": "F",
    "current": "FSGT",
    "history": "FH",
    "both": "FSGTH",
    "yesterday": "FSGTY",
    "sound": "FS",
    "sound_history": "FSH",
    "family": "FSGH",
    "relatives": "FSGTHR",
    "family_only": "FG",
}


def compare(c, unit):
    p = pairs(c)
    features_by_name = features(c)
    keep = np.arange(11) != c.goal[:, None]
    result = {
        "foil_trials": int(c.n[keep].sum()),
        "days": len(c.bird),
        "supported": len(np.unique(p.session)),
        "pairs": int(p.n.sum()),
        "cells": len(p.n),
    }
    scores = {}
    for name, keys in MODELS.items():
        x = design(np.concatenate([features_by_name[k] for k in keys], axis=2), p)
        scores[name] = report(c, p, held(c, p, x, unit))
    result["scores"] = scores
    result["comparisons"] = {
        f"{a}_to_{b}": difference(scores[a], scores[b])
        for a, b in [
            ("current", "both"),
            ("history", "both"),
            ("yesterday", "both"),
            ("sound_history", "family"),
            ("both", "relatives"),
            ("family", "both"),
            ("foil", "history"),
            ("foil", "current"),
        ]
    }
    return result


def main():
    phases = ["Read", "Final", "First", "Box"]
    r = ll.Run("0476 What predicts finch errors", phases)
    with r.stage("Read"):
        args = inputs()
    out = {}
    for phase, first, unit in [("Final", False, "bird"), ("First", True, "bird"), ("Box", False, "box")]:
        with r.stage(phase):
            out[phase] = compare(cases(*args, first=first), unit)
            print(phase, out[phase]["comparisons"]["current_to_both"], flush=True)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
