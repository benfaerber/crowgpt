"""Read the fixed 0373 predictions and keep name sets distinct across colonies."""

from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "data" / "experiments" / "0373-third-voice"


def read(folder, year):
    root = BASE / folder
    with (
        np.load(root / f"reference-{year}.npz", allow_pickle=False) as a,
        np.load(root / f"frozen-{year}.npz", allow_pickle=False) as b,
    ):
        for k in ("start", "end", "stem"):
            np.testing.assert_array_equal(a[k], b[k])
        d = {**a, **b}
    n = d["names"].sum(1)
    assert np.all(n >= 2)
    d["size"] = n
    d["day"] = np.array([s[:8] for s in d["stem"]])
    d["year"] = np.full(len(n), year)
    d["length"] = (d["end"] - d["start"]) / 1e6
    assert (d["length"] >= 0.08).all()
    return d


def code(mask, year):
    offset = 0 if year == 2020 else 15
    return mask.astype(np.int64) @ (1 << (offset + np.arange(mask.shape[1])))


def choose(scores, n):
    rank = np.argsort(np.argsort(-scores, axis=1, kind="stable"), axis=1)
    return rank < np.asarray(n).reshape(-1, 1)


def split(dev, held):
    exact = ~np.isin(held, dev)
    absent = ~np.any((held[:, None] & dev[None, :]) == held[:, None], axis=1)
    assert not np.any(absent & ~exact)
    return exact, absent


def summary(year):
    old, new = [read(phase, year) for phase in ("original", "additional")]
    assert not set(old["day"]).intersection(new["day"])
    prior = code(old["names"], year)
    actual = code(new["names"], year)
    unseen, absent = split(np.unique(prior), actual)
    counts = new["size"]
    eligible = (counts == 2) & (new["margin"] >= 50000) & (new["length"] >= 0.16) & (new["length"] <= 2)
    indices = np.flatnonzero(eligible)
    second = np.sort(new["mixed"][indices], axis=1)[:, -2]
    keep = indices[np.argsort(-second, kind="stable")[: (len(indices) + 3) // 4]]
    out = {
        "unseen": unseen,
        "absent": absent,
        "actual": actual,
        "eligible": eligible,
        "quarter": np.isin(np.arange(len(counts)), keep),
        "day": new["day"],
        "size": counts,
    }
    for k in ("mixed", "alone"):
        out[k] = code(choose(new[k], counts), year)
    return out


def describe(d, mask):
    if not mask.any():
        return {"n": 0}
    a = d["actual"][mask]
    day = d["day"][mask]
    result = {"n": int(mask.sum()), "sets": len(np.unique(a)), "dates": len(np.unique(day))}
    for k in ("mixed", "alone"):
        x = a == d[k][mask]
        result[k] = {
            "correct": int(x.sum()),
            "pooled": float(x.mean()),
            "equal_sets": float(np.mean([x[a == s].mean() for s in np.unique(a)])),
            "equal_dates": float(np.mean([x[day == s].mean() for s in np.unique(day)])),
        }
    return result


def permutation(d, mask, draws=19999):
    rng = np.random.default_rng(398)
    data = describe(d, mask)
    if not data["n"]:
        return data
    scores = []
    expected = []
    informative = 0
    for day in np.unique(d["day"][mask]):
        use = mask & (d["day"] == day)
        a = d["actual"][use]
        p = d["mixed"][use]
        informative += int(len(np.unique(a)) > 1)
        matches = p[:, None] == a[None, :]
        order = rng.random((draws, len(a))).argsort(1)
        scores.append(matches[np.arange(len(a)), order].mean(1))
        expected.append(float(matches.mean()))
    observed = data["mixed"]["equal_dates"]
    null = np.mean(scores, axis=0)
    data.update(
        expected=float(np.mean(expected)),
        excess=float(observed - np.mean(expected)),
        informative=informative,
        draws=draws,
        p=float((1 + (null >= observed - 1e-12).sum()) / (1 + draws)),
    )
    return data


def evaluate(d):
    sizes = {}
    for title, mask in [(str(k), d["size"] == k) for k in np.unique(d["size"])] + [
        ("eligible", d["eligible"]),
        ("quarter", d["quarter"]),
    ]:
        sizes[title] = {
            k: describe(d, mask & x)
            for k, x in [
                ("all", mask),
                ("observed", ~d["unseen"]),
                ("unseen", d["unseen"]),
                ("never_together", d["absent"]),
                ("within_larger", d["unseen"] & ~d["absent"]),
            ]
        }
    triple = d["size"] == 3
    return {
        "sizes": sizes,
        "primary": permutation(d, triple & d["absent"]),
        "unseen": permutation(d, triple & d["unseen"]),
    }
