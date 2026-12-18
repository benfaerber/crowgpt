import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0491-fifteen-voices"))
import partition as pt  # isort: skip
from functools import lru_cache
from itertools import combinations
from math import factorial

import numpy as np

pr = pt.pr
vs = pt.vs
Run = pt.Run

from itertools import permutations

N = 1000
K = {3: (3, 2), 5: (2, 1)}
METHODS = ["full_plain", "first_plain", "length", "level"]
METRICS = [
    "exact",
    "ARI",
    "different_day_recall",
    "both_days_sorted",
    "chance_after_sort",
    "match_given_bundles",
]


@lru_cache(maxsize=2)
def dated(k):
    """Prune the graph to splits with the known time composition per group."""
    a, b = K[k]
    g = pt.graph(a + b)
    ok = (g.groups < a * k).sum(1) == a
    translated = {0: 0}
    start = [0, 0]
    choice = []
    tail = []
    ways = [1]
    for i in range(1, len(g.start) - 1):
        count = 0
        for j in range(g.start[i], g.start[i + 1]):
            if ok[g.chosen[j]] and g.remaining[j] in translated:
                t = translated[g.remaining[j]]
                tail.append(t)
                choice.append(g.chosen[j])
                count += ways[t]
        if count:
            translated[i] = len(ways)
            ways.append(count)
            start.append(len(choice))
    count = factorial(k * a) * factorial(k * b) // ((factorial(a) * factorial(b)) ** k * factorial(k))
    assert len(g.start) - 2 in translated and ways[-1] == count
    return pt.Space(
        count, g.n, g.size, g.groups, g.edges, *(np.array(v, np.int32) for v in (start, choice, tail))
    )


def designs(d):
    times = np.unique(d["date"])
    for i, j in combinations(range(len(times)), 2):
        u = d["date"] == times[i]
        v = d["date"] == times[j]
        for k, (a, b) in K.items():
            left, right = [], []
            for name in np.unique(d["name"][u]):
                same = d["name"] == name
                early = np.flatnonzero(u & same)
                late = np.flatnonzero(v & same)
                if len(early) >= a and len(late) >= b:
                    left.append(early)
                    right.append(late)
            if len(left) >= k:
                yield (i + 1, j + 1), k, left, right


def examples(left, right, k, rng, n=N):
    a, b = K[k]
    order = vs.select(rng, np.arange(len(left)), n, k)
    rows = []
    labels = []
    for groups, count in [(left, a), (right, b)]:
        calls = vs.assemble(rng, groups, order, count)
        shuffle = rng.random(calls.shape).argsort(1)
        rows.append(np.take_along_axis(calls, shuffle, axis=1))
        labels.append(np.take_along_axis(np.repeat(order, count, axis=1), shuffle, axis=1))
    return np.hstack(rows), np.hstack(labels)


def bundle_scores(d, y, k):
    """All possible assignments of the given true groups. Compare raw cross-day distances."""
    split = K[k][0] * k
    a = np.argsort(y[:, :split], axis=1)
    b = np.argsort(y[:, split:], axis=1) + split
    dist = d[np.arange(len(d))[:, None, None], a[:, :, None], b[:, None, :]]
    cost = dist.reshape(len(a), k, K[k][0], k, K[k][1]).sum((2, 4))
    assignments = np.asarray(list(permutations(range(k))))
    totals = cost[:, np.arange(k), assignments].sum(2)
    best = totals <= totals.min(1, keepdims=True) + 1e-10
    return best / best.sum(1, keepdims=True)


def summarize(z, y, sim, val, k, match):
    score = pt.compare(z, y, sim, val, sum(K[k]))
    i, j = np.triu_indices(y.shape[1], 1)
    split = K[k][0] * k
    cross = (i < split) & (j >= split)
    truth = y[:, i] == y[:, j]
    guess = z[:, i] == z[:, j]
    both = (truth[:, ~cross] == guess[:, ~cross]).all(1)
    rate = (truth[:, cross] & guess[:, cross]).sum(1) / truth[:, cross].sum(1)
    v = np.column_stack([score[:, 3], score[:, 0], rate, both, both / factorial(k), match[:, 0]])
    top = np.argsort(-score[:, -1], kind="stable")[: len(score) // 10]
    return v.mean(0).tolist(), v[top].mean(0).tolist(), both


def reassigned(z, y, k, both):
    """When the roster is fixed, identify the permutation that makes a solution perfect, if any."""
    split = K[k][0] * k
    rows = np.flatnonzero(both)
    first = z[rows, :split]
    last = z[rows, split:]
    a = np.take_along_axis(first, np.argsort(y[rows, :split], axis=1)[:, :: K[k][0]], axis=1)
    b = np.take_along_axis(last, np.argsort(y[rows, split:], axis=1)[:, :: K[k][1]], axis=1)
    lookup = a[:, :, None] == b[:, None, :]
    assert np.all(lookup.sum(1) == 1) and np.all(lookup.sum(2) == 1)
    ranks = np.asarray(list(permutations(range(k))))
    matches = (lookup.argmax(2)[:, None, :] == ranks[None, :, :]).all(2)
    assert np.all(matches.sum(1) == 1)
    return matches.sum(0) / len(y)


def evaluate(site, d, p, case):
    pair, k, left, right = case
    seed = 492000 + vs.SITES.index(site) * 10000 + 100 * pair[0] + pair[1] * 6 + k
    rng = np.random.default_rng(seed)
    rows = np.sort(np.concatenate(left + right))
    names, m = vs.scores(d, p, rows, "independent")
    original, y = examples(left, right, k, rng)
    ix = np.searchsorted(rows, original)
    assert np.array_equal(rows[ix], original)
    assert np.array_equal(d["name"][original], np.unique(d["name"][rows])[y])
    blind_order = rng.random(ix.shape).argsort(1)
    blind_ix = np.take_along_axis(ix, blind_order, axis=1)
    back = blind_order.argsort(1)
    out = {}
    randomization = {}
    for method in METHODS:
        mat = m[:, :, names.index(method)]
        dists = mat[ix[:, :, None], ix[:, None, :]]
        match = bundle_scores(dists, y, k)
        for flag, h in (("hidden", blind_ix), ("given", ix)):
            space = pt.graph(sum(K[k])) if flag == "hidden" else dated(k)
            s = pt.normalize(mat[h[:, :, None], h[:, None, :]])
            z, val = pt.best(s, space)
            if flag == "hidden":
                z = np.take_along_axis(z, back, axis=1)
                s = pt.normalize(dists)
            label = method + "_" + flag
            metrics, top, both = summarize(z, y, s, val, k, match)
            out[label] = metrics
            if method == "full_plain":
                out[label + "_top"] = top
                if len(left) == k:
                    v = reassigned(z, y, k, both)
                    assert np.isclose(v[0], metrics[0])
                    for key, w in ((flag, v), ("bundles", match.mean(0))):
                        randomization[key] = {
                            "ties_or_better": int((w >= w[0] - 1e-12).sum()),
                            "permutations": len(w),
                            "exact_by_assignment": w.tolist(),
                        }
    return {
        "sessions": pair,
        "k": k,
        "roster": len(left),
        "early": [len(u) for u in left],
        "late": [len(u) for u in right],
        "scores": out,
        "randomization": randomization,
    }
