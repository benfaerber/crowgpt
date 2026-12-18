import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0430-contact-across-recordings")]
import contact_score as cs  # isort: skip

cv = cs.cv
Run = cv.Run
from itertools import permutations

import numpy as np
from scipy.optimize import linear_sum_assignment

GAPS = (None, 5, 10, 20)


def win(a):
    return (a > 1e-10) + 0.5 * (np.abs(a) <= 1e-10)


def pair_matrix(a, b):
    """Compare two calls, one from each bird. Columns are candidate identities."""
    delta = (a[:, None, :] - b[None, :, :]).reshape((-1, a.shape[1]))
    return win(delta[:, :, None] - delta[:, None, :])


def full_null(matrix):
    """Re-assign entire call groups, reusing all their same pair weights."""
    n = matrix.shape[0]
    assert n >= 2 and matrix.shape == (n,) * 4
    p = np.array(list(permutations(range(n))))
    i, j = np.triu_indices(n, k=1)
    scores = matrix[i, j, p[:, i], p[:, j]].mean(1)
    assert abs(scores.mean() - 0.5) < 1e-9
    obs = scores[0]
    ge = int((scores >= obs - 1e-10).sum())
    return {
        "score": float(obs),
        "at_least": ge,
        "orders": len(p),
        "p": ge / len(p),
        "highest": float(np.max(scores)),
        "ties": int((abs(scores - obs) <= 1e-10).sum()),
    }


def summarize(birds, logp, length, gaps=GAPS, details=True):
    ids = np.unique(birds)
    x = logp[:, ids]
    n = len(ids)
    assert len(birds) == len(logp) == len(length) and np.isfinite(x).all()
    pairs = []
    stats = np.zeros((n,) * 4)
    for i, j in zip(*np.triu_indices(n, k=1)):
        a, b = birds == ids[i], birds == ids[j]
        mat = pair_matrix(x[a], x[b])
        stats[i, j] = mat.mean(0)
        good = mat[:, i, j]
        diff = abs(length[a, None] - length[None, b]).ravel()
        # Two independent decisions, one random call of each identity.
        first = win(x[a, i] - x[a, j])
        second = win(x[b, j] - x[b, i])
        single = (first.mean() + second.mean()) / 2
        pairs.append(
            {
                "ids": [int(ids[i]), int(ids[j])],
                "n": len(good),
                "paired": float(good.mean()),
                "single": float(single),
                "both": float(first.mean() * second.mean()),
                "gaps": [
                    [int((diff <= g).sum()), float(good[diff <= g].sum())] for g in gaps if g is not None
                ],
            }
        )
    gaps_only = [g for g in gaps if g is not None]
    by_length = {}
    for pos, g in enumerate(gaps_only):
        wins = [r["gaps"][pos] for r in pairs if r["gaps"][pos][0]]
        by_length[str(g)] = {
            "pairs": len(wins),
            "n": int(sum(t for t, _ in wins)),
            "score": float(np.mean([s / t for t, s in wins])) if wins else None,
        }
    means = np.stack([x[birds == i].mean(0) for i in ids])
    r, c = linear_sum_assignment(-means)
    out = {
        "ids": ids.tolist(),
        "groups": [int(sum(birds == i)) for i in ids],
        "comparisons": sum(row["n"] for row in pairs),
        "bundle": ids[c].tolist(),
        "correct": int((r == c).sum()),
        "solo": float(np.mean([r["single"] for r in pairs])),
        "both": float(np.mean([r["both"] for r in pairs])),
        "paired": full_null(stats),
        "gaps": by_length,
    }
    if details:
        out["rows"] = pairs
    return out


def solve(data):
    y, t, m = data["y"], data["date"], data["noisy"]
    joint = np.intersect1d(y[(t == 5) & m], y[(t == 5) & ~m])
    standard = cs.main_groups(data)
    assert len(joint) == 4 and len(standard) == 6
    conditions = {
        "noisy": ((t != 5) & ~m, (t == 5) & m & np.isin(y, joint), False),
        "noisy_same": ((t == 5) & ~m, (t == 5) & m & np.isin(y, joint), True),
        "harmonic": ((t != 5) & ~m, (t == 5) & ~m & np.isin(y, joint), False),
        "primary_0430": (
            (t == 5) & ~m & np.isin(y, standard),
            (t == 6) & ~m & np.isin(y, standard),
            False,
        ),
    }
    result = {}
    for key, (train, test, same) in conditions.items():
        rows = result[key] = {}
        test_ids = y[test]
        ids, counts = np.unique(test_ids, return_counts=True)
        length = data["samples"][test] / 48.0
        mask = np.isin(test_ids, ids[counts > 1])
        for name, inputs in cs.METHODS.items():
            p = cs.classify(data, train, test, inputs, mixed=same)
            assert np.all(p[:, ids] > 0)
            lp = np.log(np.maximum(p, 1e-300))
            r = rows[name] = summarize(test_ids, lp, length, details=(name == "voice"))
            if not mask.all():
                r["without_singleton"] = summarize(test_ids[mask], lp[mask], length[mask], details=False)
    return result
