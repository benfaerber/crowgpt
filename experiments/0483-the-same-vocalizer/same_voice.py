import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0481-subtracting-the-calendar"))
import dehistory as dh  # isort: skip

from dataclasses import dataclass
from itertools import product

import numpy as np

le = dh.le
ll = le.ll
C = ll.CLASSES
F = np.array(ll.FAMILY)
T = np.arange(len(C))


@dataclass
class Cells:
    day: np.ndarray
    speaker: np.ndarray
    n: np.ndarray
    wait: np.ndarray


def pool(a, c, block=0):
    sessions = np.flatnonzero((a["index"] == 0) & a["last"] & ~a["disputed"])
    assert np.array_equal(a["goal"][sessions], c.goal) and np.array_equal(a["bird"][sessions], c.bird)
    mask = a["keep"] & a["last"] & ~a["disputed"] & ~np.char.startswith(a["voice"], "Unknown")
    day = np.searchsorted(a["session"][sessions], a["session"][mask])
    assert np.array_equal(a["session"][sessions][day], a["session"][mask])
    _, s = np.unique(a["voice"][mask], return_inverse=True)
    bins = a["index"][mask] // block if block else day
    (d, v, _), ix = np.unique(np.stack([day, s, bins]), axis=1, return_inverse=True)
    code = ix.ravel() * len(C) + a["call"][mask]
    n = np.bincount(code, minlength=len(d) * len(C)).reshape(-1, len(C))
    w = np.bincount(code, weights=a["peck"][mask] == 0, minlength=n.size).reshape(n.shape)
    return Cells(d, v, n, w)


def balance(x, labels):
    keys, ix = np.unique(labels, return_inverse=True)
    s = np.zeros((len(keys), x.shape[1]))
    np.add.at(s, ix, x)
    return s / np.bincount(ix)[:, None], keys


def contrast(c, h, mode="never", pair=None, other=None, target=False, offset=None):
    d = h.day
    goal = c.goal[d, None]
    foil = (h.n > 0) & (T != goal)
    sibling = F == F[goal]
    a = foil & sibling
    b = foil & ~sibling
    if pair is not None:
        i, j = pair
        a &= (goal == i) & (T == j)
    if other is not None:
        b &= T == other
    if mode == "never":
        a &= c.age[d] == 0
        b &= c.age[d] == 0
    elif mode == "matched":
        if pair is None:
            raise ValueError("specify one directed foil for age matching")
        bins = np.digitize(c.age, [1, 2, 3, 4, 6, 11])
        b &= bins[d] == bins[d, j, None]
    elif mode != "all":
        raise ValueError(mode)
    eligible = a.any(1) & b.any(1)
    if target:
        eligible &= (h.n * (T == goal)).sum(1) > 0
    if not eligible.any():
        return None
    values = h.wait / np.maximum(h.n, 1)
    if offset is not None:
        values = values + offset[d]

    def mean(mask):
        m = mask[eligible]
        return (values[eligible] * m).sum(1) / m.sum(1)

    rates = np.stack([mean(a), mean(b)], axis=1)
    by_day, days = balance(rates, d[eligible])
    by_listener, birds = balance(by_day, c.bird[days])
    diff = by_listener[:, 0] - by_listener[:, 1]
    flips = np.array(list(product((-1, 1), repeat=len(diff)))) @ diff
    return {
        "trials": [int(h.n[eligible[:, None] & mask].sum()) for mask in (a, b)],
        "speakers": len(np.unique(h.speaker[eligible])),
        "groups": len(rates),
        "days": len(days),
        "targets": np.bincount(c.goal[days], minlength=len(C)).tolist(),
        "listeners": birds.tolist(),
        "positive": int((diff > 1.0e-10).sum()),
        "zero": int((np.abs(diff) < 1.0e-10).sum()),
        "means": by_listener.mean(0).tolist(),
        "differences": diff.tolist(),
        "delta": float(diff.mean()),
        "flips": int((flips >= diff.sum() - 1.0e-10).sum()),
        "patterns": len(flips),
    }


def scan(c, h, offset):
    out = {}
    for i, j in zip(*np.where((F[:, None] == F) & ~np.eye(len(C), dtype=bool)), strict=True):
        val = {mode: contrast(c, h, mode, (i, j)) for mode in ("all", "never", "matched")}
        val["adjusted"] = contrast(c, h, "all", (i, j), offset=offset)
        if {C[i], C[j]} == {"DC", "TE"}:
            val["vs"] = {
                C[o]: {
                    "all": contrast(c, h, "all", (i, j), o),
                    "adjusted": contrast(c, h, "all", (i, j), o, offset=offset),
                    "matched": contrast(c, h, "matched", (i, j), o),
                }
                for o in T[F != F[i]]
            }
        out[C[i] + "_" + C[j]] = val
    return out


def main():
    a, last, dist = le.inputs()
    c = le.cases(a, last, dist)
    h = pool(a, c)
    adj, _ = dh.crossfit(c)
    new = dict(dh.variants(c, adj))["adjusted"]
    offset = (new - c.w) / np.maximum(1, c.n)
    out = {
        "unknown": int(c.n.sum() - h.n.sum()),
        "never": contrast(c, h),
        "require_target": contrast(c, h, target=True),
        "time": contrast(c, pool(a, c, 100)),
        "directions": scan(c, h, offset),
    }
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
