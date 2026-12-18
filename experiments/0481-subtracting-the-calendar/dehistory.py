import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for d in ("0476-history-or-confusion", "0477-the-erased-calendar", "0478-what-the-decoder-can-see"):
    sys.path.insert(0, str(HERE.parent / d))
import learned as le  # isort: skip
import erased as er  # isort: skip
import shortcuts as sh  # isort: skip

from functools import lru_cache
from itertools import product

import numpy as np
from scipy.special import expit

C = np.arange(11)


def crossfit(c):
    p = le.pairs(c)
    fields = le.features(c)
    x = le.design(np.concatenate([fields[k] for k in "FTH"], axis=2), p)
    adj = np.empty_like(c.age, dtype=float)
    coef = []
    for h in np.unique(c.box):
        k = c.box[p.session] != h
        weights = p.weight[k].copy()
        weights *= 100 * len(np.unique(p.session[k])) / weights.sum()
        beta = le.train(x[k], p.wins[k] / p.n[k], weights)[-6:]
        coef.append(beta)
        adj[c.box == h] = fields["H"][c.box == h] @ beta
    assert np.all(adj[c.age == 0] == 0)
    return adj, np.stack(coef)


def rebalance(logodds, n, w, goal):
    target = goal[:, None] == np.arange(n.shape[1])
    q = np.where(target, 0, n)
    y = np.where(target, 0, w).sum(1, keepdims=True)
    lo = np.full(y.shape, -60.0)
    hi = -lo
    for _ in range(64):
        mid = (hi + lo) / 2
        small = (q * expit(mid + logodds)).sum(1, keepdims=True) < y
        lo = np.where(small, mid, lo)
        hi = np.where(small, hi, mid)
    pred = np.where(target, w, n * expit(mid + logodds))
    assert np.allclose(pred.sum(1), w.sum(1))
    return pred


def variants(c, delta):
    yield "raw", c.w
    base = np.log((c.w + 0.5) / (c.n - c.w + 0.5))
    for name, score in [
        ("smoothed", base),
        ("adjusted", base - delta),
        ("doubled", base - 2 * delta),
        ("memory", delta),
    ]:
        yield name, rebalance(score, c.n, c.w, c.goal)


@lru_cache
def masks():
    i, j = np.triu_indices(11, 1)
    return np.stack([g[i] == g[j] for _, g in le.tr.partitions()])


def family(d):
    u = le.mc.direct(d)
    i, j = np.triu_indices(11, 1)
    v = d[i, j]
    # Midrank version of the Mann-Whitney count for six related pairs.
    order = np.sign(np.round(v[None, :] - v[:, None], 12)) * 0.5 + 0.5
    m = masks()
    frac = (m @ order.sum(1) - 18.0) / (6 * 49)
    assert np.any(np.isclose(frac, u["rank"]))
    u.update(
        {
            "maps": len(frac),
            "at_least": int((frac >= u["rank"] - 1.0e-10).sum()),
            "max_rank": float(frac.max()),
            "same": int(np.sum(np.abs(frac - u["rank"]) < 1e-10)),
        }
    )
    return u


def matrix(c, w, mask):
    m = np.zeros((11, 11, 2))
    np.add.at(m, c.goal[mask], np.stack([w[mask], c.n[mask] - w[mask]], axis=-1))
    return le.mc.choices(m)[0]


def calendars(c, w):
    rng = np.random.default_rng(481)
    tasks = []
    for b in np.unique(c.bird):
        q = c.bird == b
        t = c.goal[q]
        assert np.all(np.diff(c.date[q]) > 0)
        x = (w[q] / c.n[q])[:, t]
        tasks.append((x, rng.permutation(len(t))))
    return tasks


def inspect(x, shuffle):
    n = len(x)
    record = sh.measure(x, np.arange(n), shuffle)
    y = er.fe.center(x)
    actual = er.fe.score(y, np.arange(n))
    # Expected score is zero under random order because each row is centered.
    return record["links"], record["pairs"], actual


def never(c, restrict=False):
    group = le.tr.FAM
    good = (c.age == 0) & (C != c.goal[:, None]) & (c.n > 0)
    if restrict:
        good &= le.tr.MULTI
    z = group == group[c.goal, None]
    q = good & z
    r = good & ~z
    eligible = q.any(1) & r.any(1)

    def avg(ok):
        p = c.w / np.maximum(1, c.n)
        return ((p * ok).sum(1) / np.maximum(1, ok.sum(1)))[eligible]

    a, b = avg(q), avg(r)
    ids = c.bird[eligible]
    first = le.tr.ov.means(a, ids)
    second = le.tr.ov.means(b, ids)
    diff = first - second
    flips = np.array(list(product((-1, 1), repeat=len(diff)))) @ diff
    return {
        "days": len(a),
        "types": np.bincount(c.goal[eligible], minlength=11).tolist(),
        "trials": [int(c.n[ok & eligible[:, None]].sum()) for ok in (q, r)],
        "listeners": np.unique(ids).tolist(),
        "positive": int((diff > 0).sum()),
        "by_listener": diff.tolist(),
        "means": [float(first.mean()), float(second.mean())],
        "difference": float(diff.mean()),
        "at_least": int((flips >= diff.sum() - 1.0e-10).sum()),
        "possible": len(flips),
    }


def main():
    phases = ["Fit on other boxes", "Error maps", "Chronology"]
    run = le.ll.Run("0481 Remove predicted history from the errors", phases)
    with run.stage(phases[0]):
        c = le.cases(*le.inputs())
        term, coef = crossfit(c)
    out = {
        "coefficients": coef.tolist(),
        "never": never(c),
        "never_multi": never(c, True),
        "sound": family(c.sound),
    }
    jobs = {}
    with run.stage(phases[1]):
        for tag, w in variants(c, term):
            out[tag] = family(matrix(c, w, c.bird >= 0))
            out[tag]["drop_one"] = [le.mc.direct(matrix(c, w, c.bird != j))["rank"] for j in range(12)]
            for j, p in enumerate(calendars(c, w)):
                jobs[tag, j] = p
    with run.stage(phases[2]) as stage:
        z = er.threaded(inspect, jobs, stage)
        for tag in dict.fromkeys(k for k, j in z):
            links, pairs, scores = zip(*(z[tag, j] for j in range(12)), strict=True)
            out[tag].update(
                {
                    "links": sum(links),
                    "pairs": sum(pairs),
                    "scores": list(scores),
                    "mean_score": float(np.mean(scores)),
                }
            )
            print(tag, out[tag]["links"], out[tag]["rank"], out[tag]["mean_score"])
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
