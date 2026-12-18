import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

sys.path.insert(0, str(HERE.parent / "0371-seen-or-heard"))

import csv
import hashlib
import itertools
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from jays import DIGEST, ROOT, SPECIES, TABLE, score


def read():
    latency = ROOT / "STJA_latency_2-9-17_anon.csv"
    assert (
        hashlib.sha256(latency.read_bytes()).hexdigest()
        == "05fa66e5776db1663ba84e28ab28bf1d35d4585864d8fdf806ae4afe3973835c"
    )
    assert hashlib.sha256(TABLE.read_bytes()).hexdigest() == DIGEST
    with latency.open() as f:
        timing = list(csv.DictReader(f))
    with TABLE.open() as f:
        responses = list(csv.DictReader(f))
    assert len(timing) == 267 and len(responses) == 358
    return timing, responses


def number(r):
    raw = r["Latency"]
    return float(raw) if raw not in ("NA", "") else None


def blocks(rows, season=True):
    out = defaultdict(lambda: defaultdict(list))
    for r in rows:
        key = (
            r["State"],
            int(r["House_code"]),
            int(r["Replicate"]),
            r["Field_Season"] if season else "",
        )
        if r["Cue"] == "A" and r["Stimuli"] in ("Wah", "Wek"):
            out[key][r["Stimuli"]].append(number(r))
    return [
        (k, v["Wah"][0], v["Wek"][0])
        for k, v in sorted(out.items())
        if all(len(v[tag]) == 1 and v[tag][0] is not None for tag in ("Wah", "Wek"))
    ]


def paired(rows):
    if not rows:
        return {"houses": 0, "p": 1.0, "mean": None}
    d = np.array([a - b for _, a, b in rows])
    sites = np.array([k[1] for k, _, _ in rows])
    unique = np.unique(sites)
    diffs = np.array([d[sites == s].mean() for s in unique])
    means = np.array([score(d[sites == s]).mean() for s in unique])
    n = len(unique)
    a = np.array([0.0])
    for v in means:
        a = np.concatenate([a + v, a + 1 - v])
    assert np.isclose(a.mean() / n, 0.5)
    as_high = int((a >= means.sum() - 1e-10).sum())
    rng = np.random.default_rng(372)
    boots = rng.multinomial(n, np.ones(n) / n, size=20000) / n
    return {
        "houses": n,
        "blocks": len(rows),
        "mean": float(means.mean()),
        "positive": int((d > 0).sum()),
        "negative": int((d < 0).sum()),
        "tied": int((d == 0).sum()),
        "seconds_per_block_mean": float(d.mean()),
        "seconds_per_block_median": float(np.median(d)),
        "seconds_per_site": float(diffs.mean()),
        "site_scores": means.tolist(),
        "as_high": as_high,
        "out_of": len(a),
        "p": as_high / len(a),
        "interval": np.quantile(boots @ means, [0.025, 0.975]).tolist(),
    }


def stimuli(rows):
    both = blocks(rows)
    return {
        "main": paired(both),
        "MT": paired([v for v in both if v[0][0] == "MT"]),
        "WA": paired([v for v in both if v[0][0] == "WA"]),
        "ignore_season": paired(blocks(rows, False)),
        "capped": paired([(k, min(a, 420), min(b, 420)) for k, a, b in both]),
        "short": paired([v for v in both if max(v[1:]) < 420]),
    }


@dataclass
class Site:
    house: int
    cue: str
    state: str
    replicate: int
    counts: np.ndarray
    seconds: np.ndarray


def join(timing, responses, strict=False):
    keys = ["House_code", "State", "Replicate", "Cue", "Stimuli", "Exemplar"]
    if strict:
        keys.append("Field_Season")
    lookup = defaultdict(lambda: defaultdict(list))
    for r in timing + responses:
        if r["Stimuli"] in SPECIES[:3]:
            lookup[tuple(r[k] for k in keys)][r.get("Playback", "wait")].append(r)
    partial = defaultdict(dict)
    for key, v in lookup.items():
        house, state, rep, cue, stim = key[:5]
        if not all(len(v[name]) == 1 for name in ("wait", "Playback", "Post")):
            continue
        s = number(v["wait"][0])
        if s is None:
            continue
        k = (int(house), state, int(rep), cue)
        if stim in partial[k]:
            raise ValueError("Ambiguous match for stimulus in block")
        a, b = v["Playback"][0], v["Post"][0]
        partial[k][stim] = (s, float(a["Wah_Total"]), float(a["Wek_Total"]), float(b["Wah_Total"]))
    data = {}
    full = 0
    for (house, state, rep, cue), v in sorted(partial.items()):
        if len(v) != 3:
            continue
        full += 1
        matrix = np.array([v[k] for k in SPECIES[:3]], float)
        data.setdefault((house, cue), Site(house, cue, state, rep, matrix[:, 1:], matrix[:, 0]))
    audit = {
        "matched_rows": sum(map(len, partial.values())),
        "complete_blocks": full,
        "chosen": len(data),
        "houses": len({r.house for r in data.values()}),
    }
    return list(data.values()), audit


def contrasts(x):
    # First axis of length three represents the species in a fixed order.
    return np.array([x[i] - x[j] for i, j in itertools.combinations(range(3), 2)])


def comparisons(data, kind=0, transform=True):
    strata = defaultdict(list)
    for i, v in enumerate(data):
        strata[v.cue, v.state].append(i)
    match = np.asarray(
        [pair for indices in strata.values() for pair in itertools.combinations(indices, 2)], int
    ).reshape(-1, 2)
    fn = np.log1p if transform else lambda v: v
    xs = np.array([contrasts(fn(r.counts[:, kind])) for r in data])
    ys = np.array([contrasts(fn(r.seconds)) for r in data])
    return xs, ys, match, list(strata.values())


def differences(a, b, left, right):
    return score((a[left] - a[right]) * (b[left] - b[right])).mean(-1)


def dynamic(data, kind=0, transform=True, formal=False, n=19999):
    x, y, m, units = comparisons(data, kind, transform)
    result = {"houses": 0, "p": 1.0, "mean": None}
    if not len(m):
        return result
    left, right = m.T
    v = differences(x, y, left, right)
    sites = np.array([r.house for r in data])
    unique, ix = np.unique(sites, return_inverse=True)
    active = np.unique(m)
    nsites = len(np.unique(sites[active]))
    assert (sites[left] != sites[right]).all()
    result = {
        "houses": nsites,
        "site_pairs": len(v),
        "mean": float(v.mean()),
        "taxon_rank": float(score(x * y).mean()),
    }
    if not formal:
        return result
    rng = np.random.default_rng(3721)
    # Hold the within-house stimulus profiles together.
    null = np.empty(n)
    for i in range(0, n, 500):
        size = min(n - i, 500)
        perm = np.tile(np.arange(len(data)), (size, 1))
        for u in units:
            perm[:, u] = np.array(u)[rng.random((size, len(u))).argsort(1)]
        null[i : i + size] = score((x[left] - x[right]) * (y[perm[:, left]] - y[perm[:, right]])).mean(
            (1, 2)
        )
    p = float((1 + np.sum(null >= v.mean() - 1e-12)) / (n + 1))
    n_all = len(unique)
    counts = rng.multinomial(n_all, np.full(n_all, 1 / n_all), size=20000)
    w = counts[:, ix[left]] * counts[:, ix[right]]
    good = w.sum(1) > 0
    result.update(
        {
            "p": p,
            "interval": np.quantile((w[good] @ v) / w[good].sum(1), [0.025, 0.975]).tolist(),
            "null_mean": float(null.mean()),
            "nonempty": int(good.sum()),
            "groups": sorted(len(t) for t in units),
        }
    )
    return result


def leave_out(data):
    out = []
    for v in data:
        candidates = [q.counts[:, 0] for q in data if q.cue == v.cue and q.house != v.house]
        if len(candidates):
            # Average the totals across other houses before comparing treatment order.
            out.append(score(contrasts(np.mean(candidates, axis=0)) * contrasts(v.seconds)))
    return float(np.mean(out)) if out else None


def analyze(timing, responses):
    data, audit = join(timing, responses)
    strict, strict_audit = join(timing, responses, strict=True)
    result = {
        "join": audit,
        "same_season_join": strict_audit,
        "main": dynamic(data, formal=True),
        "untransformed": dynamic(data, transform=False),
        "same_season": dynamic(strict),
        "wek": dynamic(data, kind=1),
        "after": dynamic(data, kind=2),
        "other_houses": leave_out(data),
    }
    for cue in ("A", "V"):
        u = [r for r in data if r.cue == cue]
        result[cue] = {"rows": len(u), "values": dynamic(u), "other_houses": leave_out(u)}
    return result
