"""Assign names to two series of answers to the same three waveforms."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0451-new-finches")]
import second_day as sd  # isort: skip
from collections import defaultdict
from itertools import combinations

import numpy as np

ps = sd.ps


def choices(series, sex, reverse=False, relation="all", exclude=False, enroll="all"):
    first, last = (2, 1) if reverse else (1, 2)
    a = [s for s in series if s.sex == sex and s.day == first and sd.chosen(s, enroll)]
    b = [s for s in series if s.sex == sex and s.day == last]
    groups = defaultdict(list)
    for s in b:
        groups[s.files].append(s)
    for group in groups.values():
        ref = group[0]
        block = [s for s in a if s.kind != ref.kind and not (exclude and s.speaker == ref.speaker)]
        assert all(not set(r.files) & set(ref.files) for r in block)
        assert all((s.speaker, s.kind) == (ref.speaker, ref.kind) for s in group)
        pool = [sd.pool([r for r in block if r.listener == i]) for i in range(6)]
        for u, v in combinations(sorted(group, key=lambda s: s.listener), 2):
            assert u.listener < v.listener
            if relation == "same" and u.relation != v.relation:
                continue
            if relation == "nonmate" and "mate" in (u.relation, v.relation):
                continue
            if relation == "mate" and "mate" not in (u.relation, v.relation):
                continue
            yield u, v, pool


def win(v):
    return (v > 1e-12) + 0.5 * (abs(v) <= 1e-12)


def pair(dist):
    """Rows are test series. Target entry i,j is the score for assigning i to 0 and j to 1."""
    assert len(dist) == 2
    delta = dist[1] - dist[0]
    valid = (dist < 1.0e99).all(axis=0) & np.isfinite(dist).all(axis=0)
    ans = win(delta[:, None] - delta[None, :])
    return np.where(valid[:, None] & valid[None, :], ans, 0.5)


def query_matrix(enroll, x, y, method="main"):
    refs = [sd.profile(t, method) for t in enroll]
    tests = [sd.profile(t, method) for t in (x, y)]
    return pair(sd.distance(refs, tests))


def single(enroll, x, y):
    """Expected assignment score when the two queries consist of one delay each."""
    # Average using multiplicities of 50 ms bins. Even a single delay gets the 0415 smoothing.
    u, v = sd.inside(x), sd.inside(y)
    if not len(u) or not len(v):
        return np.ones((6, 6)) * 0.5
    edges = np.arange(100000, 800001, 50000)
    counts = [np.histogram(b, edges)[0] / len(b) for b in (u, v)]
    ref = [sd.profile(t) for t in enroll]
    d = sd.distance(ref, [sd.profile(np.array([a])) for a in edges[:-1]])
    p = d[:, :, None] - d[:, None, :]
    w = win(p[None, :, :, :] - p[:, None, :, :])
    z = np.einsum("a,b,abij->ij", counts[0], counts[1], w)
    valid = (d < 1e99).all(0)
    return np.where(valid[:, None] & valid[None, :], z, 0.5)


def equal(enroll, x, y, rng):
    """Reduce the larger query sample to the smaller count, 100 seeded draws."""
    u, v = sd.inside(x), sd.inside(y)
    n = min(len(u), len(v))
    if n == 0:
        return np.ones((6, 6)) * 0.5
    ref = [sd.profile(t) for t in enroll]
    draws = [sd.profile(rng.choice(a, n, replace=False)) for _ in range(100) for a in (u, v)]
    d = sd.distance(ref, draws)
    return np.mean([pair(d[i : i + 2]) for i in range(0, len(draws), 2)], axis=0)


def summarize(by_pair):
    """Carry the reference assignment across every appearance of a listener."""
    if not by_pair:
        return None, None
    pair_scores = []
    results = []
    for (i, j), bundle in sorted(by_pair.items()):
        m = np.mean(bundle, axis=0)
        assert np.allclose(m + m.T, 1.0)
        z = m[sd.ORDER[:, i], sd.ORDER[:, j]]
        results.append({"listeners": [int(i), int(j)], "sets": len(bundle), "score": float(z[0])})
        pair_scores.append(z)
    vals = np.mean(pair_scores, axis=0)
    assert abs(vals.mean() - 0.5) < 1.0e-10
    return results, vals


def one_sex(series, sex, method="main", window="full", minimum=0, detail=False, **options):
    rng = np.random.default_rng(452)
    by_pair = defaultdict(list)
    scores = []
    rows = []
    for u, v, refs in choices(series, sex, **options):
        x, y = u.times[window], v.times[window]
        sizes = [len(sd.inside(t)) for t in (x, y)]
        if min(sizes) < minimum:
            continue
        if method == "single":
            ans = single(refs, x, y)
        elif method == "equal":
            ans = equal(refs, x, y, rng)
        else:
            ans = query_matrix(refs, x, y, method)
        i, j = u.listener, v.listener
        by_pair[i, j].append(ans)
        scores.append(ans[i, j])
        rows.append(
            {
                "a": i,
                "b": j,
                "type": u.kind,
                "speaker": u.speaker,
                "relations": [u.relation, v.relation],
                "delays": sizes,
                "score": float(ans[i, j]),
                "order": [u.order, v.order],
            }
        )
    sums, z = summarize(by_pair)
    if sums is None:
        return {"pairs": 0, "choices": 0}, None
    out = {
        "pairs": len(by_pair),
        "choices": len(scores),
        "empty": sum(min(r["delays"]) == 0 for r in rows),
        "raw": float(np.mean(scores)),
        "wins": int((np.asarray(scores) == 1).sum()),
        "ties": int((np.asarray(scores) == 0.5).sum()),
        "paired": sums,
    }
    if detail:
        out["tests"] = rows
    return out, z


def main(series):
    tests = {
        "main": {"detail": True},
        "median": {"method": "median"},
        "count": {"method": "count"},
        "same": {"relation": "same"},
        "both_nonmates": {"relation": "nonmate"},
        "one_mate": {"relation": "mate"},
        "nonmate_ref": {"enroll": "other"},
        "no_speaker": {"exclude": True},
        "reverse": {"reverse": True},
        "first": {"window": "first"},
        "last": {"window": "last"},
        "single": {"method": "single"},
        "equal": {"method": "equal"},
    }
    for n in (1, 10, 25, 50):
        tests["both_" + str(n)] = {"minimum": n}
    out = {}
    for key, opt in tests.items():
        r = {}
        z = {}
        for sex in ps.TYPES:
            r[sex], z[sex] = one_sex(series, sex, **opt)
        if all(v is not None for v in z.values()):
            r["reference"] = sd.summarize(z)
        out[key] = r
    s = out["main"]["reference"]["pooled"]
    out["passes"] = s["score"] >= 0.65 and s["p"] <= 0.05
    return out
