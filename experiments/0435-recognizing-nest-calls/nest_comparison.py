import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0433-around-the-nest-call")]
import nest_company as nc  # isort: skip

nm = nc.nm
Run = nm.Run


from collections import defaultdict
from dataclasses import dataclass
from itertools import product

import numpy as np
from sklearn.linear_model import LogisticRegression

METHODS = {
    "voice": ("ear", "spectrum"),
    "ear": ("ear",),
    "spectrum": ("spectrum",),
    "target_level": ("mic_level",),
    "background": ("background_ear", "background_spectrum"),
    "length": ("length",),
}


def marks():
    d = nm.voice.read()
    files, groups, nests, match, bad, _ = nm.read()
    kind = []
    for i, (year, s, j) in enumerate(zip(d["year"], d["stem"], d["row"])):
        m = files[year][s][j]
        g = groups[year]
        assert m.name == d["name"][i] and m.start == d["start"][i]
        if s not in nests or (s, j) in bad or g.sex[g.names.index(m.name)] != "Female":
            kind.append("-")
        elif (s, j) in match:
            kind.append("selected")
        elif nc.note(m):
            kind.append("extra")
        elif "beg" in nc.wording(m):
            kind.append("-")
        else:
            kind.append("control")
    d["kind"] = np.array(kind)
    d["received"] = d["db"][np.arange(len(kind)), d["mic"]]
    assert np.all(d["quiet"] >= 0)
    return d


@dataclass(frozen=True)
class Cell:
    name: str
    year: int
    a: np.ndarray
    b: np.ndarray

    @property
    def weight(self):
        return len(self.a) * len(self.b) / (len(self.a) + len(self.b))


def groups(d, positive):
    available = {"selected": ("selected",), "extra": ("extra",), "expanded": ("selected", "extra")}[
        positive
    ]
    rows = defaultdict(lambda: [[], []])
    for j, (year, name, stem, kind) in enumerate(zip(d["year"], d["name"], d["stem"], d["kind"])):
        if kind == "control" or kind in available:
            rows[year, name, stem][int(kind == "control")].append(j)
    return [
        Cell(k, int(y), np.array(a), np.array(b))
        for (y, k, _), (a, b) in sorted(rows.items())
        if a and b
    ]


def training(cells, reverse=()):
    mass = defaultdict(float)
    for c in cells:
        mass[c.name] += c.weight
    index = []
    target = []
    weights = []
    for c in cells:
        for label, ids in ((1, c.a), (0, c.b)):
            index.extend(ids)
            target.extend([label ^ (c.name in reverse)] * len(ids))
            weights.extend([c.weight / mass[c.name] / len(ids)] * len(ids))
    assert len(set(index)) == len(index)
    return np.array(index), np.array(target), np.array(weights) / np.mean(weights)


def project(d, train, test, method="voice", reverse=()):
    i, y, w = training(train, reverse)
    j, _, _ = training(test)
    for k in ("name", "stem", "date", "sha"):
        assert not np.intersect1d(d[k][i], d[k][j]).size
    blocks = [nm.voice.matrix(d[k], i, j) for k in METHODS[method]]
    a, b = [np.column_stack(z) for z in zip(*blocks)]
    model = LogisticRegression(C=10, max_iter=800, tol=1e-7)
    model.fit(a, y, sample_weight=w)
    assert model.n_iter_.max() < model.max_iter
    out = np.full(len(d["name"]), np.nan)
    out[j] = model.decision_function(b)
    return out


def include(d, a, b, gate):
    length = d["end"] - d["start"]
    duration = abs(length[a] - length[b]) <= 50_000
    received = abs(d["received"][a] - d["received"][b]) <= 3
    channel = d["mic"][a] == d["mic"][b]
    return {
        "none": np.ones_like(a, bool),
        "duration": duration,
        "level": received,
        "channel": channel,
        "all": duration & received & channel,
        "isolation": np.minimum(d["margin"][a], d["margin"][b]) > 300_000,
    }[gate]


def compare(d, cells, values, gate="none"):
    result = defaultdict(list)
    for c in cells:
        a, b = np.repeat(c.a, len(c.b)), np.tile(c.b, len(c.a))
        use = include(d, a, b, gate)
        if not use.any():
            continue
        diff = values[a[use]] - values[b[use]]
        assert np.isfinite(diff).all()
        w = nm.ri.win(diff)
        # Preserve the original cell weight per eligible pair within this female.
        result[c.name].append(
            (
                c.year,
                c.weight * len(w) / len(a),
                w.mean(),
                len(w),
                len(np.unique(a[use])),
                len(np.unique(b[use])),
            )
        )
    return {
        name: {
            "year": int(z[0][0]),
            "rank": float(np.average([a[2] for a in z], weights=[a[1] for a in z])),
            "cells": len(z),
            "pairs": int(sum(a[3] for a in z)),
            "positive": int(sum(a[4] for a in z)),
            "negative": int(sum(a[5] for a in z)),
        }
        for name, z in result.items()
    }


def summarize(s):
    if not s:
        return {"n": 0}
    return {
        "n": len(s),
        "score": float(np.mean([r["rank"] for r in s])),
        **{key: sum(r[key] for r in s) for key in ("pairs", "positive", "negative", "cells")},
    }


def describe(scores):
    return {
        "rows": list(scores.values()),
        "pooled": summarize(list(scores.values())),
        **{str(y): summarize([s for s in scores.values() if s["year"] == y]) for y in (2020, 2022)},
    }


def transfer(
    d, method="voice", train="selected", test="selected", gate="none", reversals=(), cache=None
):
    if cache is None:
        cache = {}
    results = {}
    for yr in (2020, 2022):
        a = [k for k in groups(d, train) if k.year != yr]
        b = [k for k in groups(d, test) if k.year == yr]
        if not a or not b:
            continue
        flips = tuple(sorted({k.name for k in a if k.name in reversals}))
        key = (yr, train, test, method, flips)
        if key not in cache:
            cache[key] = project(d, a, b, method, flips)
        out = compare(d, b, cache[key], gate)
        for name, item in out.items():
            assert name not in results
            if name in reversals:
                item["rank"] = 1 - item["rank"]
            results[name] = item
    return results


def shuffle(d, stage=None):
    birds = sorted({k.name for k in groups(d, "selected")})
    cache = {}
    obs = transfer(d, cache=cache)
    n = len(birds)
    draws = []
    for i, swap in enumerate(product((False, True), repeat=n)):
        flips = [b for b, s in zip(birds, swap) if s]
        z = transfer(d, reversals=flips, cache=cache)
        draws.append([z[b]["rank"] for b in birds])
        if stage and (i % 8 == 0 or (i + 1) == 2**n):
            stage.update(i + 1, 2**n)
    rank = np.mean(draws, axis=1)
    assert np.isclose(rank[0], rank[-1])
    at_least = int((rank >= rank[0] - 1e-10).sum())
    stats = describe(obs)
    stats.update(
        {
            "draws": len(draws),
            "at_least": at_least,
            "p": at_least / len(draws),
            "expected": float(rank.mean()),
            "models": len(cache),
        }
    )
    return stats
