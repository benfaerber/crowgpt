"""Equal subjects, bird-disjoint sensitivity and small matched samples."""

import itertools
from functools import cache

import numpy as np


def disjoint(sessions, focal=None):
    """Maximum live matching using the numerically earliest session set to break ties."""
    links = {}
    for sid, edge in sorted(sessions.items()):
        assert len(edge) == 2 and edge[0] != edge[1]
        if focal is None or focal.intersection(edge):
            links.setdefault(frozenset(edge), sid)

    @cache
    def search(nodes):
        if not nodes:
            return ()
        pivot = min(nodes)
        best = search(nodes - {pivot})
        for key, sid in links.items():
            if pivot in key and key.issubset(nodes):
                trial = tuple(sorted((sid, *search(nodes - key))))
                if (-len(trial), trial) < (-len(best), best):
                    best = trial
        return best

    return search(frozenset().union(*links))


def signs(values):
    """Exact upper tail including ties. Reused bird pairs violate independence."""
    x = np.array(values)
    if not len(x):
        return {"n": 0}
    assert len(x) <= 18 and np.isfinite(x).all()
    draws = np.array(list(itertools.product([-1, 1], repeat=len(x))), dtype=np.int8) @ x
    return {
        "n": len(x),
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "positive": int((x > 1e-12).sum()),
        "p": float((draws >= x.sum() - 1e-10).mean()),
        "omit_range": np.quantile((x.sum() - x) / (len(x) - 1), [0, 1]).tolist() if len(x) > 1 else None,
        "differences": x.tolist(),
    }


def pair_test(live, replay, value):
    """live maps sessions to both birds. replay maps sessions to one focal ID."""
    ids = set(replay.values()).intersection(set().union(*live.values()))

    def baseline(k):
        return np.mean([value[s] for s, bird in replay.items() if bird == k])

    diffs = []
    for k in sorted(ids):
        score = np.mean([value[s] for s, pair in live.items() if k in pair])
        diffs.append(score - baseline(k))
    subset = disjoint(live, ids)
    separate = [value[s] - baseline(min(ids.intersection(live[s]))) for s in subset]
    return {"all": signs(diffs), "separate": signs(separate), "live_sessions": list(subset)}


def leave_vertex(live, value):
    """All sessions incident to the omitted bird leave together."""
    birds = sorted(set().union(*live.values()))
    means = []
    for k in birds:
        kept = [value[s] for s, edge in live.items() if k not in edge]
        if kept:
            means.append(np.mean(kept))
    return {"subjects": len(birds), "range": np.quantile(means, [0, 1]).tolist() if means else None}
