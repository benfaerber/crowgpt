"""Rank by the classifier before any test calls are pooled."""

from itertools import permutations

import numpy as np
import season_audio as sa

nm = sa.nm
METHODS = {
    "voice": ("ear", "spectrum"),
    "length": ("length",),
    "level": ("level",),
    "background": ("background_ear", "background_spectrum"),
    "spectrum": ("spectrum",),
    "ear": ("ear",),
    "first": ("m0_ear", "m0_spectrum"),
    "center": ("center_ear", "center_spectrum"),
}


def eligible(data, cohort, extra=False, guard=0, method="voice"):
    home = np.where(data["year"] == 2022, 2022, 2020) == cohort
    test = (data["kind"] == "nest") & home
    train = (data["kind"] == "winter") & home & (data["margin"] >= guard)
    if not extra:
        train &= np.isin(data["name"], np.unique(data["name"][test]))
    if method == "background":
        valid = data["gap"] >= 0
    elif method == "center":
        valid = data["centered"]
    else:
        valid = np.ones(len(test), bool)
    return train & valid, test & valid


def probabilities(data, train, test, method):
    names = np.unique(data["name"][train])
    assert np.isin(data["name"][test], names).all()
    assert not np.intersect1d(data["sha"][train], data["sha"][test]).size
    y = np.searchsorted(names, data["name"])
    a = np.flatnonzero(train)
    b = np.flatnonzero(test)
    p = nm.voice.fit_fold(data, y, a, b, METHODS[method], len(names))
    assert p.min() > 0 and np.allclose(p.sum(1), 1)
    return y[test], p, np.bincount(y[train])


def rank_null(y, p):
    """Return per-identity rank and every whole-identity assignment within this colony."""
    n = p.shape[1]
    test_ids = np.unique(y)
    delta = p[:, :, None] - p[:, None, :]
    w = ((delta > 1e-12) + 0.5 * (abs(delta) <= 1e-12)).sum(2)
    rank = (w - 0.5) / (n - 1)
    mean = np.stack([rank[y == i].mean(0) for i in test_ids])
    # Absent test identities remain competitors but are not swapped into the subset.
    choices = np.array(list(permutations(test_ids)), int)
    values = mean[np.arange(len(test_ids)), choices].mean(1)
    if len(test_ids) == n:
        assert abs(values.mean() - 0.5) < 1e-9
    return mean[np.arange(len(test_ids)), test_ids], values


def exact(values):
    ge = int((values >= values[0] - 1e-10).sum())
    return {
        "rank": float(values[0]),
        "orders": len(values),
        "at_least": ge,
        "p": ge / len(values),
        "expected": float(values.mean()),
    }


def evaluate(data, cohort, method="voice", guard=0, extra=False, subset="all", pairs=False):
    train, test = eligible(data, cohort, extra, guard, method)
    if subset == "aligned":
        test &= ~data["disputed"]
    if subset == "first_year":
        test &= data["year"] != 2021
    if subset == "shared":
        test &= data["shared"]
    if subset == "other":
        test &= ~data["shared"]
    y, p, n = probabilities(data, train, test, method)
    ids = np.unique(y)
    rank, null = rank_null(y, p)
    hit = y == p.argmax(1)
    rows = [
        {"id": int(i), "test": int((y == i).sum()), "hit": int(hit[y == i].sum()), "rank": float(r)}
        for i, r in zip(ids, rank)
    ]
    out = {
        "train": n.tolist(),
        "rows": rows,
        "n": len(y),
        "birds": len(ids),
        "hit": int(hit.sum()),
        "first": float(np.mean([r["hit"] / r["test"] for r in rows])),
        **exact(null),
    }
    if pairs:
        length = (data["end"] - data["start"])[test] / 1000
        q = out["assignment"] = nm.ri.summarize(y, np.log(p), length)
        assert abs(q["solo"] - null[0]) < 1e-8
    return out, null


def combine(results):
    (a, x), (b, y) = results
    n, m = a["birds"], b["birds"]
    values = (n * x[:, None] + m * y[None, :]).ravel() / (n + m)
    return {
        "A": a,
        "B": b,
        "pooled": {
            "birds": n + m,
            "hit": a["hit"] + b["hit"],
            "n": a["n"] + b["n"],
            "first": (a["first"] * n + b["first"] * m) / (n + m),
            **exact(values),
        },
    }


def audit(data):
    detail = []
    for stem in np.unique(data["stem"]):
        ix = data["stem"] == stem
        use = ix & data["aligned"]
        z = data["alignment"][use]
        detail.append(
            {
                "n": int(ix.sum()),
                "aligned": int(use.sum()),
                "subset": str(data["kind"][ix][0]),
                "mean_db": z.mean(0).tolist(),
                "med_db": np.median(z, 0).tolist(),
                "first_peak": int(z.mean(0).argmax()) - 2,
                "year": int(stem[:4]),
            }
        )
    return {
        "audio": detail,
        "hashes": len(set(data["sha"])),
        "missing_gaps": int((data["gap"] < 0).sum()),
        "winter": int((data["kind"] == "winter").sum()),
        "nest": int((data["kind"] == "nest").sum()),
    }


def main_scores(data):
    tests = {k: {"method": k, "pairs": k in ("voice", "length")} for k in METHODS}
    tests.update({k: {"subset": k} for k in ("first_year", "aligned", "shared", "other")})
    tests.update({"strict": {"guard": sa.SEC}, "extra": {"extra": True}})
    out = {}
    for key, opts in tests.items():
        out[key] = combine([evaluate(data, year, **opts) for year in sa.YEAR])
    r = out["voice"]
    out["passes"] = (
        r["pooled"]["rank"] >= 0.70
        and r["pooled"]["p"] <= 0.05
        and min(r[k]["rank"] for k in ("A", "B")) > 0.5
    )
    return out
