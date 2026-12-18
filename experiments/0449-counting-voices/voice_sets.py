"""Count alternatives in balanced, artificial groups of real calls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0450-opening-the-call")]
import first_excerpt as fx  # isort: skip
import numpy as np

rd = fx.rd
fl = fx.fl
Run = fx.Run

DRAWS = 1000
TESTS = ("5>1", "3>1", "5>3", "5>3>1")
SITES = ("contact", "A", "B")


def load(site):
    if site == "contact":
        d = rd.cs.cv.load()
        assert rd.cs.cv.WIDTH == fx.WIDTH
        d.update(name=d["y"], sha=d["hash"], power=d["level"][:, 0])
        for k in rd.KEYS:
            d["first_" + k] = d["start_" + k]
        d = fl.subset(d, (~d["noisy"]) & np.isin(d["date"], [5, 6]))
    else:
        d = fx.read(site)
    assert len(np.unique(d["sha"])) == len(d["name"])
    return d


def blocks(d, kind):
    key = "stem" if kind == "recording" else "date"
    out = []
    for i, t in enumerate(np.unique(d[key])):
        mask = d[key] == t
        if kind == "background":
            mask &= d["pre_valid"]
        rows = np.flatnonzero(mask)
        names, counts = np.unique(d["name"][rows], return_counts=True)
        present = names[counts >= 5]
        focal = names[counts >= 15]
        if len(present) < 5 or not len(focal):
            continue
        out.append((i, rows[np.isin(d["name"][rows], present)]))
    return out


def scores(d, p, rows, kind):
    w = rd.coefficients(p)[:, [0, 3]]
    i, j = np.triu_indices(len(rows), 1)
    cols = {}
    for part in ("first", "full", "fixed0", "fixed1", "pre"):
        key = "" if part == "full" else part + "_"
        if key + "ear" not in d:
            continue
        if part == "pre" and kind != "background":
            continue
        x = rd.normalize(d, p, key)[rows]
        a = fl.distance(x, w, i, j)
        cols[part] = a[:, 0]
        if part in ("first", "full"):
            cols[part + "_plain"] = a[:, 1]
    for name, x in (("length", d["length"][:, 0]), ("level", d["power"])):
        cols[name] = np.abs(x[rows[i]] - x[rows[j]])
    m = np.full((len(rows), len(rows), len(cols)), np.inf)
    m[i, j] = m[j, i] = np.column_stack(list(cols.values()))
    assert np.isfinite(m[i, j]).all()
    return list(cols), m


def roster(y):
    names, counts = np.unique(y, return_counts=True)
    assert counts.min() >= 5 and len(names) >= 5
    return [np.flatnonzero(y == v) for v in names], np.flatnonzero(counts >= 15)


def select(rng, items, n, d):
    return np.asarray(items)[rng.random((n, len(items))).argsort(1)[:, :d]]


def assemble(rng, ids, choices, k):
    n, m = choices.shape
    a = np.empty((n, m, k), int)
    for j, q in enumerate(ids):
        use = np.where(choices == j)
        a[use] = select(rng, q, len(use[0]), k)
    return a.reshape(n, m * k)


def draw(rng, ids, i, n=DRAWS, independent=False):
    solo = select(rng, ids[i], n, 15)
    all_ids = np.arange(len(ids))
    if independent:
        trio = assemble(rng, ids, select(rng, all_ids, n, 3), 5)
        many = assemble(rng, ids, select(rng, all_ids, n, 5), 3)
    else:
        others = select(rng, all_ids[all_ids != i], n, 4)
        added = assemble(rng, ids, others, 5)
        trio = np.column_stack([solo[:, :5], added[:, :10]])
        many = np.column_stack([solo[:, :3], added.reshape(n, 4, 5)[:, :, :3].reshape(n, 12)])
    return np.stack([solo, trio, many], axis=0)


def measure(m, sets):
    """Return 1, 3, 5 caller scores for every sampled row. Never include the diagonal."""
    i, j = np.triu_indices(15, 1)
    means = m[sets[:, :, i], sets[:, :, j]].mean(2)
    near = m[sets[:, :, :, None], sets[:, :, None, :], 0].min(3).mean(2)
    assert np.isfinite(means).all() and np.isfinite(near).all()
    return np.dstack([means, near])


def compare(values):
    a, b, c = values
    return np.stack(
        [
            fl.ms.win(c - a),
            fl.ms.win(b - a),
            fl.ms.win(c - b),
            ((c - b > 1e-12) & (b - a > 1e-12)).astype(float),
        ],
        axis=2,
    )


def report(names, scores):
    return {q: row.tolist() for q, row in zip(names, scores, strict=True)}


def evaluate(d, p, kind, seed):
    out = []
    names = []
    for i, rows in blocks(d, kind):
        rng = np.random.default_rng(seed + i)
        labels, m = scores(d, p, rows, kind)
        names = labels + ["nearest_first"]
        y = d["name"][rows]
        ids, focal = roster(y)
        scores_by_id = []
        offsets = []
        for j in focal:
            sets = draw(rng, ids, j, independent=kind == "independent")
            values = measure(m, sets)
            scores_by_id.append(compare(values))
            offsets.append(values[:, :, 0].mean(1).tolist())
        v = np.stack(scores_by_id)
        out.append(
            {
                "group": i + 1,
                "n": len(y),
                "birds": len(ids),
                "focals": len(focal),
                "scores": report(names, v.mean((0, 1))),
                "by_focal": v[:, :, 0, :].mean(1).tolist(),
                "mean_distances": offsets,
                "first_half": v[:, : DRAWS // 2, 0, :].mean((0, 1)).tolist(),
                "second_half": v[:, DRAWS // 2 :, 0, :].mean((0, 1)).tolist(),
            }
        )
    summary = {
        "groups": out,
        "focals": sum(g["focals"] for g in out),
        "scores": {key: np.mean([g["scores"][key] for g in out], axis=0).tolist() for key in names},
    }
    return summary


def species(sites):
    same = set.intersection(*(set(d["scores"]) for d in sites))
    if not same:
        return {"scores": {}, "passes": False}
    q = {k: np.mean([d["scores"][k] for d in sites], axis=0).tolist() for k in sorted(same)}
    a, b = q["first"], q["length"]
    return {"scores": q, "passes": a[0] >= 0.75 and a[2] >= 0.60 and a[0] > b[0] and a[2] > b[2]}


def run(site, p, st):
    d = load(site)
    assert not set(d["sha"]) & set(fx.wa.nm.voice.read()["sha"])
    tests = ["nested", "independent"]
    if site != "contact":
        tests += ["recording", "background"]
    out = {}
    for j, key in enumerate(tests):
        seed = 44900 + 100 * SITES.index(site) + j * 20
        out[key] = evaluate(d, p, key, seed)
        st.update(j + 1, len(tests))
    return out
