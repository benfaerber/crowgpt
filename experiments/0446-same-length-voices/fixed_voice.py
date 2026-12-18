"""Match reference durations while keeping query eligibility independent of the labels."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0445-follow-the-voice")]
import follow as fl  # isort: skip
import numpy as np

rd = fl.rd
Run = rd.Run

from itertools import permutations

GAPS = (5, 1, 2, 10, 20, None)
LABELS = ("start", "start_plain", "end", "end_plain", "full", "full_plain", "duration", "level", "low")


def matrix(d, train, query, p):
    x, y = np.where(query[:, None] & train[None, :])
    assert (d["hash"][x] != d["hash"][y]).all()
    w = rd.coefficients(p)[:, [0, 3]]
    distances = [fl.distance(rd.normalize(d, p, pre), w, x, y) for pre in ("start_", "end_", "")]
    v = np.abs(d["length"][x, 0] - d["length"][y, 0])
    level = np.abs(d["level"][x, 0] - d["level"][y, 0])
    low = np.abs(d["low"][x] - d["low"][y]).mean(1)
    s = np.full((len(d["y"]), len(d["y"]), len(LABELS)), np.nan)
    s[x, y] = np.column_stack([*distances, v, level, low])
    return s


def assignment(table):
    """Row is a reference bird, column the test group. Missing rows receive half credit."""
    n = len(table)
    perms = np.array(list(permutations(range(n))))
    scores = table[np.arange(n), perms].mean(1)
    ge = (scores >= scores[0] - 1e-10).sum(0)
    return {
        "arrangements": len(scores),
        "results": {
            k: {"score": float(z), "at_least": int(r), "p": float(r / len(scores))}
            for k, z, r in zip(LABELS, scores[0], ge, strict=True)
        },
    }


def paired(d, s, train, query, gap, form=False):
    a = d["y"]
    ids = np.unique(a[train])
    assert np.array_equal(ids, np.unique(a[query]))
    n = len(ids)
    q = np.flatnonzero(query)
    z = np.zeros((n, n, len(LABELS)))
    nref = np.zeros(n, int)
    support = []
    counts = 0
    for i in range(n):
        for j in range(i + 1, n):
            left = np.flatnonzero(train & (a == ids[i]))
            right = np.flatnonzero(train & (a == ids[j]))
            gap_samples = np.abs(d["samples"][left, None] - d["samples"][None, right])
            take = np.ones(gap_samples.shape, bool) if gap is None else gap_samples <= 48 * gap
            if form:
                take &= d["form"][left, None] == d["form"][None, right]
            if not np.any(take):
                continue
            u, v = np.nonzero(take)
            # Each pair contributes the same number of reference choices to both birds.
            d1 = s[np.ix_(q, left[u])]
            d2 = s[np.ix_(q, right[v])]
            assert np.isfinite(d1).all() and np.isfinite(d2).all()
            w = fl.ms.win(d2 - d1).mean(1)
            means = np.stack([w[a[q] == k].mean(0) for k in ids])
            z[i] += means
            z[j] += 1 - means
            nref[i] += 1
            nref[j] += 1
            counts += len(u) * int(((a[q] == ids[i]) | (a[q] == ids[j])).sum())
            support.append([i, j, len(u), float(means[i, 0]), float(1 - means[j, 0])])
    ok = nref > 0
    z[ok] /= nref[ok, None, None]
    z[~ok] = 0.5
    result = assignment(z)
    result.update(
        {
            "rivals": nref.tolist(),
            "reference_pairs": sum(r[2] for r in support),
            "pair_coverage": len(support),
            "combinations": counts,
            "pairs": support,
            "bird_scores": np.diag(z[:, :, 0]).tolist(),
        }
    )
    return result


def groups(d, key):
    y, t, m = d["y"], d["date"], d["noisy"]
    if key == "variant":
        left, right = (t != 5) & ~m, (t == 5) & m
    else:
        a, b = (5, 6) if key == "forward" else (6, 5)
        left, right = (t == a) & ~m, (t == b) & ~m
    ids = np.intersect1d(y[left], y[right])
    assert len(ids) == (4 if key == "variant" else 6)
    keep = np.isin(y, ids)
    return left & keep, right & keep


def test(d, p, key, st):
    tr, te = groups(d, key)
    score = matrix(d, tr, te, p)
    results = {}
    for i, gap in enumerate(GAPS):
        results[str(gap)] = paired(d, score, tr, te, gap)
        st.update(i + 1, len(GAPS) + 1)
    results["match_form"] = paired(d, score, tr, te, 5, True)
    st.update(len(GAPS) + 1, len(GAPS) + 1)
    return results
