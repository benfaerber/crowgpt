"""Assign individual replies and permute complete timing references."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0416-listener-controls")]
import matched_id as m  # isort: skip

from dataclasses import dataclass
from itertools import combinations, permutations

import numpy as np


@dataclass(frozen=True)
class Trial:
    original: int
    replay: int
    birds: tuple
    stimulus: int
    first: np.ndarray
    second: np.ndarray
    precise: np.ndarray
    near: np.ndarray

    @property
    def both(self):
        return (self.first >= 0) & (self.second >= 0)


def study():
    data, _, labels = m.rep.inputs()
    mapping = m.l.audit.replay_map()
    design, _ = m.l.audit.sd.book()
    names = sorted({who for _, p in design.values() for who in p})
    trials = []
    extra = []

    def delay(v, past=False):
        return np.where(v["old" if past else "new"], v["first_lag" if past else "next_lag"], -1)

    for k, (s, w, matched) in sorted(labels.items()):
        if matched:
            continue
        v = data[k]
        ids = (names.index(mapping[k][2]), names.index(w))
        assert ids[0] != ids[1]
        trials.append(Trial(s, k, ids, s, delay(v, True), delay(v), v["precise"], v["near"]))
    for i, j in combinations(sorted(labels), 2):
        if mapping[i][:2] != mapping[j][:2] or labels[i][1] == labels[j][1]:
            continue
        u, v = data[i], data[j]
        _, x, y = np.intersect1d(u["index"], v["index"], assume_unique=True, return_indices=True)
        ids = (names.index(labels[i][1]), names.index(labels[j][1]))
        extra.append(
            Trial(
                i,
                j,
                ids,
                mapping[i][0],
                delay(u)[x],
                delay(v)[y],
                u["precise"][x] & v["precise"][y],
                u["near"][x] | v["near"][y],
            )
        )
    assert len(trials) == 13 and len(extra) == 2
    assert sum(t.both.sum() for t in trials) == 807 and sum(t.both.sum() for t in extra) == 153
    return trials, extra


def response_table(ref, width=50):
    edges = np.arange(100, 801, width) * 1000
    counts = np.stack([np.histogram(r["main"], edges)[0] for r in ref]) + 0.5
    c = np.pad(counts, ((0, 0), (1, 1)), mode="symmetric")
    sm = c[:, :-2] + 2 * c[:, 1:-1] + c[:, 2:]
    return sm / sm.sum(1, keepdims=True)


def codes(x, n):
    if len(x) and (x.min() < 100000 or x.max() > 800000):
        raise ValueError("Delay outside the tested range")
    return np.minimum((x - 100000) * n // 700000, n - 1)


def credit(x):
    return (x > 1e-12) + 0.5 * (np.abs(x) <= 1e-12)


def choose(first, second, prob):
    """All hypothetical assignments of A and B to an earlier record pair.
    Return joint decisions, then individual decisions under equal priors.
    """
    a, b = [np.log(prob[:, codes(x, prob.shape[1])]) for x in (first, second)]
    relative = a - b
    return (
        credit(relative[:, None] - relative[None, :]),
        credit(a[:, None] - a[None, :]),
        credit(b[None, :] - b[:, None]),
    )


def paired(first, second, ref):
    """Recompute full-profile decisions separately from 0416."""
    main = np.stack([m.l.transform(d, "main") for d in ref])

    def distance(x):
        query = m.l.transform({"main": x[x >= 0]}, "main")
        return np.linalg.norm(main - query, axis=1)

    diff = distance(second) - distance(first)
    return (
        credit(diff[:, None] - diff[None, :])
        if np.isfinite(diff).all()
        else np.full((len(ref), len(ref)), 0.5)
    )


def cube(ref, trials):
    p = response_table(ref)
    data = []
    for t in trials:
        x, y = t.first[t.both], t.second[t.both]
        ident, one, two = choose(x, y, p)
        data.append(
            np.stack(
                [
                    ident.mean(-1),
                    0.5 * (one.mean(-1) + two.mean(-1)),
                    paired(t.first, t.second, ref),
                    paired(x, y, ref),
                ]
            )
        )
    return np.stack(data)


def roles(ids):
    x = set(ids[:, 0])
    y = set(ids[:, 1])
    return [sorted(s) for s in (x - y, y - x, x & y) if s]


def reference_perms(ids, size):
    """Unique joint orders preserving each listener's role type."""
    strata = roles(ids)
    choices = [np.array(list(permutations(s))) for s in strata]
    n = int(np.prod([len(c) for c in choices]))
    out = np.tile(np.arange(size, dtype=np.int16), (n, 1))
    step = 1
    for columns, choice in zip(strata, choices):
        out[:, columns] = choice[(np.arange(n) // step) % len(choice)]
        step *= len(choice)
    return out


def null(values, ids, orders, exact):
    ix = np.arange(len(ids))
    observed = values[ix, :, ids[:, 0], ids[:, 1]].mean(0)
    total = len(orders)
    out = np.zeros((total, values.shape[1]))
    for j, (a, b) in enumerate(ids):
        out += values[j, :, orders[:, a], orders[:, b]] / len(ids)
    summary = {}
    for i, k in enumerate(("joint", "one", "full_profile", "matched_profile")):
        v = out[:, i]
        high = int((v >= observed[i] - 1e-12).sum())
        summary[k] = {
            "observed": float(observed[i]),
            "mean": float(v.mean()),
            "at_least": high,
            "p": (high + int(not exact)) / (total + int(not exact)),
            "central_95": np.quantile(v, [0.025, 0.975]).tolist(),
        }
    return {"orders": total, **summary}


def permute(ref, trials):
    ids = np.array([t.birds for t in trials])
    values = cube(ref, trials)
    people = np.unique(ids)
    orders = reference_perms(ids, len(ref))
    assert len(orders) == 518400 and len(people) == 14
    rng = np.random.default_rng(417)
    unblocked = np.tile(np.arange(len(ref)), (99999, 1))
    unblocked[:, people] = people[rng.random((99999, len(people))).argsort(1)]
    return {
        "role_sizes": list(map(len, roles(ids))),
        "exact": null(values, ids, orders, True),
        "unrestricted": null(values, ids, unblocked, False),
    }


def single(ref, t, prob, mask):
    if not mask.any():
        return None
    x, y = t.first[mask], t.second[mask]
    a = choose(x, y, prob[list(t.birds)])[0][0, 1]
    med = np.array([np.median(ref[k]["main"]) for k in t.birds])
    earlier = credit((med[0] - med[1]) * (x - y))
    return {
        "n": len(x),
        "score": float(a.mean()),
        "correct": int((a == 1).sum()),
        "ties": int((a == 0.5).sum()),
        "median_rule": float(earlier.mean()),
    }


def summarize(ref, trials):
    report = {}
    for key in ("main", "precise", "remove", "both", "fine", "coarse"):
        p = response_table(ref, {"fine": 25, "coarse": 100}.get(key, 50))
        rows = []
        for t in trials:
            keep = t.both
            if key in ("precise", "both"):
                keep &= t.precise
            if key in ("remove", "both"):
                keep &= ~t.near
            z = single(ref, t, p, keep)
            if z is not None:
                rows.append({"sessions": [t.original, t.replay], "listeners": list(t.birds), **z})
        if not rows:
            continue
        score = np.array([r["score"] for r in rows])
        n = [r["n"] for r in rows]
        r = {
            "comparisons": len(rows),
            "answers": sum(n),
            "weighted": float(np.average(score, weights=n)),
            "mean": float(score.mean()),
            "median_rule": float(np.mean([v["median_rule"] for v in rows])),
            "positive": int((score > 0.5 + 1e-12).sum()),
            "ties": sum(r["ties"] for r in rows),
            "correct": sum(r["correct"] for r in rows),
        }
        if key == "main":
            r["rows"] = rows
        report[key] = r
    return report


def independent(trials):
    for k in range(len(trials), 0, -1):
        for batch in combinations(range(len(trials)), k):
            if len({t.stimulus for w, t in enumerate(trials) if w in batch}) != k:
                continue
            if len({b for i in batch for b in trials[i].birds}) == 2 * k:
                return list(batch)
    return []


def stability(trials, rows):
    ids = np.array([t.birds for t in trials])
    s = np.array([t.stimulus for t in trials])
    v = np.array([z["score"] for z in rows])
    subset = independent(trials)
    return {
        "omit_listener": [float(v[~np.any(ids == k, axis=1)].mean()) for k in np.unique(ids)],
        "omit_source": [float(v[s != k].mean()) for k in np.unique(s)],
        "disjoint": [trials[i].replay for i in subset],
        "disjoint_score": float(v[subset].mean()),
    }
