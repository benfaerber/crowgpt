"""Never enroll on the target recording day. Reassign whole identities, not files."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import marked_audio as ma  # isort: skip
import math
from collections import defaultdict
from dataclasses import dataclass
from itertools import permutations, product

import numpy as np


@dataclass
class Fold:
    train: np.ndarray
    test: np.ndarray
    names: np.ndarray
    p: np.ndarray


def select(d, stage):
    label = "beg" if stage == "juvenile" else "call"
    return (d["age"] == stage) & (d["label"] == label)


def win(v):
    return (v > 1e-12) + 0.5 * (np.abs(v) <= 1e-12)


def run_fold(d, tr, te, model):
    names = np.unique(d["name"][tr])
    y = np.full(len(d["name"]), -1)
    y[tr] = np.searchsorted(names, d["name"][tr])
    assert not np.intersect1d(d["date"][tr], d["date"][te]).size and len(names) > 1
    sha = {"quiet": "low_sha", "first": "start_sha"}.get(model, "sha")
    assert not np.intersect1d(d[sha][tr], d[sha][te]).size
    p = ma.wa.nm.voice.fit_fold(d, y, tr, te, ma.BLOCKS[model], len(names))
    assert np.allclose(p.sum(1), 1)
    return Fold(tr, te, names, p)


def folds(d, stage, model="voice", restrict=None):
    ok = select(d, stage)
    if model == "first":
        ok &= d["detected"] > 0
    if restrict == "matched":
        ok &= d["matched"]
    if restrict == "separate":
        ok &= d["separated"]
    day = d["date"]
    for a, b in product(np.unique(day[ok]), repeat=2):
        if a == b or (a > b) != (restrict == "reverse"):
            continue
        tr = np.flatnonzero(ok & (day == a))
        te = np.flatnonzero(ok & (day == b))
        if restrict == "distinct_index":
            tr = tr[~np.isin(d["master"][tr], d["master"][te])]
        tr = ma.mn.subset_per_id(
            d["name"], tr, minimum=3 if restrict == "three" else 1, first=restrict == "one"
        )
        if restrict == "first_file":
            te = ma.mn.subset_per_id(d["name"], te, first=True)
        if len(np.unique(d["name"][tr])) < 2:
            continue
        if not np.intersect1d(d["name"][tr], d["name"][te]).size:
            continue
        yield run_fold(d, tr, te, model)


def hierarchical(by_bird):
    """Input maps territory, bird to one score or one array per date pair."""
    if not by_bird:
        raise ValueError("empty support")
    blocks = defaultdict(list)
    for (k, _), u in by_bird.items():
        blocks[k].append(np.mean(u, axis=0))
    territories = [np.mean(xs, axis=0) for xs in blocks.values()]
    return np.mean(territories, axis=0), territories


def primary_set(d, indices):
    sets = defaultdict(set)
    for i in indices:
        sets[d["date"][i], d["territory"][i], d["sex"][i]].add(d["name"][i])
    return {k: sorted(v) for k, v in sorted(sets.items())}


def draw(rosters, seed=444):
    count = math.prod(math.factorial(len(s)) for s in rosters.values())
    rng = np.random.default_rng(seed)
    if count > 50000:
        return ma.mn.reassign({k: len(v) for k, v in rosters.items()}, rng, 49999)
    indices = product(*(permutations(range(len(x))) for x in rosters.values()))
    matrix = np.array([list(sum(tuples, ())) for tuples in indices])
    stops = np.cumsum([len(v) for v in rosters.values()])[:-1]
    return dict(zip(rosters, np.split(matrix, stops, axis=1), strict=True))


def reference(d, stage, tests):
    mapping = primary_set(d, np.flatnonzero(select(d, stage)))
    perms = draw(mapping)
    by_bird = defaultdict(list)
    for f in tests:
        a, b = d["date"][f.train[0]], d["date"][f.test[0]]
        for key, group in mapping.items():
            if key[0] != a or len(group) < 2:
                continue
            target = (b, *key[1:])
            test_group = mapping.get(target, [])
            if not set(test_group) & set(group):
                continue
            ranks = ma.mn.rank(f.p[:, np.searchsorted(f.names, group)])
            means = np.stack([ranks[d["name"][f.test] == name].mean(0) for name in test_group])
            for name in sorted(set(test_group) & set(group)):
                i = perms[key][:, group.index(name)]
                j = perms[target][:, test_group.index(name)]
                by_bird[key[1], name].append(means[j, i])
    z, territories = hierarchical(by_bird)
    assert abs(z.mean() - 0.5) < 1e-10
    v = np.array([seq[0] for seq in territories])
    signs = np.array(list(product((-1, 1), repeat=len(v))))
    n = int((z >= z[0] - 1e-10).sum())
    better = int(((signs * (v - 0.5)).mean(1) >= v.mean() - 0.5 - 1e-10).sum())
    return {
        "rank": float(z[0]),
        "assignments": len(z),
        "at_least": n,
        "p": n / len(z),
        "signs": len(signs),
        "sign_at_least": better,
        "sign_p": better / len(signs),
    }


def site_match(d, f, who, files, rivals):
    # Restrict to same location on both dates for target and alternative,
    # including all their enrollment files. No best site selected after fitting.
    sites = set(d["site"][files])
    if len(sites) != 1:
        return np.zeros_like(rivals)
    (loc,) = sites
    same = np.array([all(d["site"][f.train[d["name"][f.train] == b]] == loc) for b in f.names])
    return rivals & same if same[who] else np.zeros_like(rivals)


def assess(d, tests, contrast="primary"):
    stats = defaultdict(list)
    n = right = 0
    tied = expected = 0.0
    files = set()
    for f in tests:
        tb = d["name"][f.test]
        source = np.array([f.train[np.flatnonzero(d["name"][f.train] == v)[0]] for v in f.names])
        for i, name in enumerate(f.names):
            a = tb == name
            if not a.any():
                continue
            k = source[i]
            rivals = f.names != name
            if contrast != "all":
                if contrast != "territory":
                    rivals &= d["sex"][source] == d["sex"][k]
                if contrast != "sex":
                    rivals &= d["territory"][source] == d["territory"][k]
                if contrast == "mutual":
                    rivals &= np.isin(f.names, tb)
                if contrast == "same_site":
                    rivals = site_match(d, f, i, f.test[a], rivals)
            if not rivals.any():
                continue
            delta = f.p[a, i, None] - f.p[a][:, rivals]
            first = (delta.min(1) >= -1e-12) / (1 + (np.abs(delta) <= 1e-12).sum(1))
            stats[d["territory"][k], name].append(
                [float(win(delta).mean()), float(first.mean()), 1 / (1 + rivals.sum())]
            )
            files.update(f.test[a])
            n += int(a.sum())
            best = f.p[a] >= f.p[a].max(1, keepdims=True) - 1.0e-12
            right += int((f.p[a].argmax(1) == i).sum())
            tied += float((best[:, i] / best.sum(1)).sum())
            expected += a.sum() / len(f.names)
    if not stats:
        return {"birds": 0}
    mean, by_t = hierarchical(stats)
    return {
        "birds": len(stats),
        "groups": len(by_t),
        "cases": sum(map(len, stats.values())),
        "tested_files": len(files),
        "appearances": n,
        "top_all": right,
        "tied_first_all": tied,
        "expected_all": float(expected),
        "rank": float(mean[0]),
        "first": float(mean[1]),
        "baseline": float(mean[2]),
        "territory_rank": [float(x[0]) for x in by_t],
        "bird_rank": [float(np.mean(x, axis=0)[0]) for x in stats.values()],
    }


def main(d, stage, st):
    out = {}
    original = list(folds(d, stage))
    for key in ("primary", "sex", "territory", "all", "same_site", "mutual"):
        out[key] = assess(d, original, key)
    # Exploratory. Does a difference in enrollment counts alone induce a similar ranking?
    freq = []
    for t in original:
        names, num = np.unique(d["name"][t.train], return_counts=True)
        assert np.array_equal(names, t.names)
        freq.append(Fold(t.train, t.test, t.names, np.broadcast_to(num, t.p.shape)))
    out["count"] = assess(d, freq)
    ref = reference(d, stage, original)
    assert abs(out["primary"]["rank"] - ref["rank"]) < 1.0e-10
    out["reference"] = ref
    out["reference_one"] = reference(d, stage, list(folds(d, stage, restrict="one")))
    out["passes"] = ref["rank"] >= 0.7 and ref["p"] <= 0.05
    extra = {k: (k, None) for k in ma.BLOCKS if k != "voice"}
    extra.update(
        {k: ("voice", k) for k in ("one", "first_file", "three", "reverse", "matched", "separate")}
    )
    extra["separate_quiet"] = ("quiet", "separate")
    extra["different_index"] = ("voice", "distinct_index")
    for i, (key, (method, sel)) in enumerate(extra.items()):
        out[key] = assess(
            d, folds(d, stage, method, sel), "same_site" if key == "different_index" else "primary"
        )
        st.update(i + 1, len(extra))
    return out
