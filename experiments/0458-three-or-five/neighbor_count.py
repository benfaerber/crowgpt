"""Use the expected number of repeats to distinguish two possible group sizes."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0449-counting-voices")]
import voice_sets as vs  # isort: skip
import numpy as np

Run = vs.Run

N = 1000
DECISIONS = ("balanced", "correct_3", "correct_5", "choice", "ties_3", "ties_5")
RECOVERY = ("lists_3", "lists_5", "perfect_3", "perfect_5", "edges_3", "edges_5")


def group_rows(d, mode):
    key = "stem" if mode == "recording" else "date"
    for i, t in enumerate(np.unique(d[key])):
        keep = d[key] == t
        if mode == "background":
            keep &= d["pre_valid"]
        names, n = np.unique(d["name"][keep], return_counts=True)
        good = names[n >= (7 if mode == "uneven" else 5)]
        if len(good) >= 5:
            yield i, np.flatnonzero(keep & np.isin(d["name"], good))


def select_counts(rng, ids, order, counts):
    pieces = [vs.assemble(rng, ids, order[:, [j]], size) for j, size in enumerate(counts)]
    return np.column_stack(pieces)


def pairs(y, rng, mode, n=N):
    """Select the examples before shuffling positions. The original index never enters the decision."""
    train = y.copy()
    if mode == "scramble":
        rng.shuffle(train)
    ids, _ = vs.roster(train)
    roster = np.arange(len(ids))
    order = vs.select(rng, roster, n, 5)
    if mode == "uneven":
        a = select_counts(rng, ids, vs.select(rng, roster, n, 3), [3, 5, 7])
        b = select_counts(rng, ids, order, [1, 2, 3, 4, 5])
    elif mode == "independent":
        a = vs.assemble(rng, ids, vs.select(rng, roster, n, 3), 5)
        b = vs.assemble(rng, ids, order, 3)
    else:
        both = vs.assemble(rng, ids, order, 5).reshape(n, 5, 5)
        a = both[:, :3, :].reshape(n, 15)
        b = both[:, :, :3].reshape(n, 15)
    vals = np.stack([a, b])
    return np.take_along_axis(vals, rng.random(vals.shape).argsort(2), axis=2), train


def jumps(u):
    """Last distance must be the self-edge, excluded. Larger score favors five callers."""
    ordered = np.sort(u, axis=2)[:, :, :14]
    assert np.isfinite(ordered).all()
    size = ordered[:, :, 13] - ordered[:, :, 0]
    delta = (ordered[:, :, 2] - ordered[:, :, 1]) - (ordered[:, :, 4] - ordered[:, :, 3])
    return np.divide(delta, size, out=np.zeros_like(delta, dtype=float), where=size > 1e-12).mean(1)


def density(order, k):
    """Fraction of possible directed k-nearest links inside each local group."""
    n, m = order.shape[:2]
    a = np.zeros((n, m, m))
    np.put_along_axis(a, order[:, :, :k], 1.0, axis=-1)
    included = a + np.eye(m)
    count = ((included @ a) * included).sum((1, 2))
    return count / (m * k * (k + 1))


def local(u, truth, k):
    # This is a diagnostic of recovered identities. Keep it separate from the two decisions.
    order = u.argsort(2)[:, :, :4]
    neighbors = truth[np.arange(len(u))[:, None, None], order[:, :, :k]]
    hit = neighbors == truth[:, :, None]
    correct = hit.all(2)
    return density(order, 2) - density(order, 4), np.stack(
        [correct.mean(1), correct.all(1), hit.mean((1, 2))]
    )


def measure(m, examples, y, main):
    measures = []
    recovery = []
    for k, ix in zip((4, 2), examples, strict=True):
        u = m[ix[:, :, None], ix[:, None, :]]
        primary = jumps(u)
        overlap, known = local(u[:, :, :, main], y[ix], k)
        measures.append(np.column_stack([primary, overlap]))
        recovery.append(known)
    return np.stack(measures), np.stack(recovery, axis=1).reshape(6, -1)


def performance(measures):
    a, b = measures
    hits = vs.fl.ms.win(-a)
    correct = vs.fl.ms.win(b)
    return np.stack(
        [0.5 * (hits + correct), hits, correct, vs.fl.ms.win(b - a), abs(a) <= 1e-12, abs(b) <= 1e-12],
        axis=2,
    ).mean(0)


def evaluate(d, p, mode, seed):
    results = []
    for i, rows in group_rows(d, mode):
        labels, m = vs.scores(d, p, rows, mode)
        primary = labels.index("full_plain")
        names = labels + ["overlap"]
        examples, y = pairs(d["name"][rows], np.random.default_rng(seed + i), mode)
        z, r = measure(m, examples, y, primary)
        by_method = performance(z)
        results.append(
            {
                "group": i + 1,
                "birds": len(np.unique(y)),
                "calls": len(y),
                "scores": vs.report(names, by_method),
                "recovery": r.mean(1).tolist(),
                "first_half": performance(z[:, : N // 2])[primary].tolist(),
                "second_half": performance(z[:, N // 2 :])[primary].tolist(),
            }
        )
    return {**summary(results), "groups": results}


def summary(rows):
    if not rows or not all(r["scores"] for r in rows):
        return {"scores": {}}
    names = rows[0]["scores"]
    v = {q: np.mean([r["scores"][q] for r in rows], axis=0).tolist() for q in names}
    z = v["full_plain"]
    return {
        "scores": v,
        "recovery": np.mean([r["recovery"] for r in rows], axis=0).tolist(),
        "passes": z[0] >= 0.65
        and min(z[1:3]) >= 0.55
        and z[0] > max(v[q][0] for q in ("length", "level")),
    }


def run(site, p, st):
    d = vs.load(site)
    assert not set(d["sha"]) & set(vs.fx.wa.nm.voice.read()["sha"])
    tests = ["nested", "independent", "uneven", "scramble"]
    if site != "contact":
        tests += ["recording", "background"]
    out = {}
    for i, k in enumerate(tests):
        seed = 45800 + 200 * vs.SITES.index(site) + i * 20
        out[k] = evaluate(d, p, k, seed)
        st.update(i + 1, len(tests))
    return out
