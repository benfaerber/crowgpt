"""Load fixed timing marks from previous experiments and weight by contributor."""

import json
import pickle
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
import itertools

from sequences import MAIN, OUT, load, scan

DATA = scan.DATA / "experiments"
RAVEN = "common-raven"


def named():
    data = pickle.loads(
        (DATA / "0147-how-early-is-count-predictable/sequences.pkl").read_bytes()
    )
    for r in data:
        if r["group"] != "named":
            continue
        a, b = r["spans"].T
        if max(np.diff(a)) <= 150:
            yield {
                "who": r["who"],
                "rid": r["rid"],
                "species": "named",
                "group": "named",
                "series": [{"a": a, "b": b, "n": len(a), "w6": r["w6"]}],
            }


@lru_cache(maxsize=1)
def all_files():
    orig = load()
    extra = [
        r
        for r in pickle.loads((DATA / "0170-fresh-recordings/blocks.pkl").read_bytes())
        if r["group"] == "new"
    ]
    train = [r for r in orig if r["species"] == MAIN and r["group"] == "train"]
    known = {f["who"] for f in train}
    novel = [r for r in orig + extra if r["who"] not in known and r["group"] != "video"]
    return {
        "train": train,
        "test": [r for r in novel if r["group"] == "test" and r["species"] == MAIN],
        "recovered": [
            r for r in novel if r["group"] == "recovered" and r["species"] == MAIN
        ],
        "raven": [r for r in novel if r["species"] == RAVEN],
        "others": [r for r in novel if r["species"] not in (MAIN, RAVEN)],
        "beyond": [r for r in novel if r["species"] != MAIN],
        "video": [r | {"species": "mixed"} for r in orig if r["group"] == "video"],
        "named": list(named()),
    }


def pulses(group, limit=120, threshold=10):
    for w, rid, half, kind, t, v, ok in pickle.loads((OUT / "pulses.pkl").read_bytes()):
        if not half or kind != (MAIN if group == "test" else RAVEN):
            continue
        ix = np.r_[0, np.flatnonzero(np.diff(t) > limit) + 1, len(t)]
        seq = [
            {"a": t[i:j], "n": j - i, "clean": bool(ok[i:j].all())}
            for i, j in itertools.pairwise(ix)
            if j - i >= 3
            and t[i] >= 151 + limit
            and np.ptp(v[i:j]) <= threshold
            and min(np.diff(t[i:j])) >= 30
        ]
        if seq:
            yield {"who": w, "rid": rid, "group": group, "species": kind, "series": seq}


def intervals(x, clock="a"):
    a = x["a"] if clock != "mid" else 0.5 * (x["a"] + x["b"])
    if clock not in ["a", "mid"]:
        a = x[clock]
    return np.diff(a.astype(float)) * 10


def runs(files, minimum, maximum=10**6, clean=False, people=1):
    rows = [
        (r, x)
        for r in files
        for x in r["series"]
        if minimum <= x["n"] <= maximum and (not clean or x["clean"])
    ]
    count = Counter(s for s, w in {(r["species"], r["who"]) for r, x in rows})
    return [(f, x) for f, x in rows if count[f["species"]] >= people]


def weights(rows):
    ids = [(r["species"], r["who"], r["rid"]) for r, x in rows]
    nf = Counter(ids)
    npers = Counter((s, w) for s, w, i in nf)
    ns = Counter(s for s, w in npers)
    return np.array(
        [1 / (len(ns) * ns[s] * npers[s, w] * nf[s, w, k]) for s, w, k in ids]
    )


def aggregate(rows, values, draws=3000, detail=False):
    """Averaging order: decisions, train, recording, contributor, species."""
    if not rows:
        return {}
    w = weights(rows)
    names = sorted({f["who"] for f, _ in rows})
    index = {name: i for i, name in enumerate(names)}
    v = np.column_stack(list(values.values()))
    assert len(v) == len(rows) and np.isfinite(v).all() and np.isclose(w.sum(), 1)
    stats = defaultdict(lambda: defaultdict(list))
    for (f, _), z in zip(rows, w[:, None] * v, strict=True):
        stats[f["species"]][f["who"]].append(z)
    est = w @ v
    result = {
        "n": len(rows),
        "recordings": len({f["rid"] for f, x in rows}),
        "contributors": len(names),
        "species": len(stats),
    }
    rng = np.random.default_rng(173)
    boot = np.zeros((draws, v.shape[1]))
    random = rng.exponential(size=(draws, len(names)))
    by = {}
    for s, persons in stats.items():
        x = (
            np.array([np.sum(g, 0) for g in persons.values()])
            * len(persons)
            * len(stats)
        )
        u = random[:, [index[k] for k in persons]]
        b = (u @ x) / u.sum(1, keepdims=True)
        boot += b / len(stats)
        if detail:
            by[s] = {
                "people": len(persons),
                "n": sum(len(g) for g in persons.values()),
                "estimates": dict(zip(values, x.mean(0).tolist())),
            }
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    result["estimates"] = {k: [a, b, c] for k, a, b, c in zip(values, est, lo, hi)}
    if detail:
        result["by_species"] = by
    return result


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
