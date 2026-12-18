"""Equal-length calls, matched references and an identity-shuffle comparison."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_excerpt as fx  # isort: skip
import numpy as np

rd = fx.rd
fl = fx.fl

from collections import defaultdict
from itertools import combinations

TOLERANCES = (5, 1, 20, None)
DRAWS = 19999


def distances(d, p, crow=False):
    date = d["date"]
    take = date[:, None] > date[None, :]
    if crow:
        for k in ("territory", "sex", "age"):
            take &= d[k][:, None] == d[k][None, :]
    i, j = np.where(take)
    assert (d["whole_sha"][i] != d["whole_sha"][j]).all()
    both = rd.coefficients(p)[:, [0, 3]]
    cols = {}
    order = {
        "first": "first_",
        "middle": "middle_",
        "last": "last_",
        "full": "entire_" if crow else "",
        "pre": "pre_",
    }
    if crow:
        order["quiet"] = "quiet_"
    else:
        order.update(fixed0="fixed0_", fixed1="fixed1_")
    for name, prefix in order.items():
        with_plain = name in ("first", "full")
        x = rd.normalize(d, p, prefix)
        y = fl.distance(x, both if with_plain else both[:, :1], i, j)
        cols[name] = y[:, 0]
        if with_plain:
            cols[name + "_plain"] = y[:, 1]
    for k, x in (("length", np.log(d["micros"] / 1e6)), ("level", d["power"])):
        cols[k] = np.abs(x[i] - x[j])
    a = np.column_stack(list(cols.values()))
    assert np.isfinite(a).all()
    mat = np.full((*take.shape, len(cols)), np.nan)
    mat[i, j] = a
    return list(cols), mat


def eligible(d, left, right, ms=None, shared=""):
    delta = np.abs(d["micros"][left, None] - d["micros"][None, right])
    ok = np.ones(delta.shape, bool) if ms is None else delta <= ms * 1000
    if shared:
        ok &= d["stem"][left, None] == d["stem"][None, right]
        if shared == "near":
            ok &= np.abs(d["start"][left, None] - d["start"][None, right]) <= 60_000_000
    i, j = np.where(ok)
    return left[i], right[j]


def compare(matrix, q, a, b):
    # A query is paired with the same two references for all features.
    diff = matrix[q[:, None], b] - matrix[q[:, None], a]
    assert np.isfinite(diff).all()
    return fl.ms.win(diff).mean(1)


def as_dict(labels, values):
    return {k: float(t) for k, t in zip(labels, values, strict=True)}


def support(d, labels, matrix, keep, match=(), gap=5, shared="", crow=False, control=""):
    if control:
        keep = keep & d[control + "_valid"]
    c = rd.cases(d, include=keep, match=match, block="territory" if crow else None)
    indices = [i for i, k in enumerate(labels) if k not in {"pre", "quiet"} or k == control]
    names = [labels[i] for i in indices]
    obs = defaultdict(list)
    filled = defaultdict(list)
    dates = rivals = used = triples = samples = 0
    queries = set()
    for r in c:
        values = []
        rivals += len(r.rivals)
        for t in r.rivals.values():
            a, b = eligible(d, r.correct, t, gap, shared)
            if not len(a):
                continue
            used += 1
            samples += len(a)
            triples += len(a) * len(r.query)
            values.append(compare(matrix, r.query, a, b).mean(0)[indices])
        if values:
            dates += 1
            queries.update(r.query)
            obs[r.group, r.bird].append(np.mean(values, 0))
        missing = len(r.rivals) - len(values)
        total = np.sum(values, 0) if values else np.zeros(len(names))
        filled[r.group, r.bird].append((total + 0.5 * missing) / len(r.rivals))
    res = {
        "all_birds": len(filled),
        "birds": len(obs),
        "dates_total": len(c),
        "dates": dates,
        "rivals_total": rivals,
        "rivals": used,
        "queries": len(queries),
        "triples": triples,
        "reference_pairs": samples,
    }
    for key, tables in [("supported", obs), ("filled", filled)]:
        if not tables:
            continue
        data = np.stack([np.mean(v, 0) for v in tables.values()])
        res[key] = as_dict(names, data.mean(0))
        if key == "supported":
            res["by_bird"] = data[:, 0].tolist()
            if len(data) > 1:
                rest = (data[:, 0].sum() - data[:, 0]) / (len(data) - 1)
                res["omit_focal"] = [float(rest.min()), float(rest.max())]
        if crow:
            m, groups = fl.ms.hierarchical(tables)
            res[key + "_territory"] = as_dict(names, m)
            res[key + "_blocks"] = [float(v[0]) for v in groups]
    return res


def shuffle(d, labels, matrix, within=False, draws=DRAWS, seed=450):
    """Shuffle groups among the roster for each date. Missing rivals always contribute .5."""
    roster = {}
    perms = {}
    rng = np.random.default_rng(seed)
    days = np.unique(d["date"])
    for t in days:
        for g in np.unique(d["tree"][d["date"] == t]) if within else [0]:
            mask = d["date"] == t
            if within:
                mask &= d["tree"] == g
            names = np.unique(d["name"][mask])
            roster[t, g] = {b: np.flatnonzero(mask & (d["name"] == b)) for b in names}
            n = len(names)
            perms[t, g] = np.vstack([np.arange(n), rng.random((draws, n)).argsort(1)])
    keys = ["first", "first_plain", "level", "length"]
    cols = [labels.index(k) for k in keys]
    by_bird = defaultdict(list)
    for (t, g), left in roster.items():
        if len(left) < 2:
            continue
        for v in days[days > t]:
            right = roster.get((v, g), {})
            common = sorted(set(left) & set(right))
            if not common:
                continue
            q = np.concatenate(list(right.values()))
            boundaries = np.cumsum([len(a) for a in right.values()])
            table = np.full((len(left), len(right), len(keys)), 0.5)
            for i, j in combinations(range(len(left)), 2):
                a, b = eligible(d, left[list(left)[i]], left[list(left)[j]], ms=5)
                if not len(a):
                    continue
                z = compare(matrix, q, a, b)[:, cols] - 0.5
                delta = np.stack([m.mean(0) for m in np.split(z, boundaries[:-1])]) / (len(left) - 1)
                table[i] += delta
                table[j] -= delta
            for name in common:
                x = perms[t, g][:, list(left).index(name)]
                y = perms[v, g][:, list(right).index(name)]
                by_bird[name].append(table[x, y])
    if not by_bird:
        return {"birds": 0}
    z = np.mean([np.mean(v, 0) for v in by_bird.values()], axis=0)
    ge = np.sum(z >= z[0] - 1e-10, axis=0)
    return {
        "birds": len(by_bird),
        "arrangements": len(z),
        "score": as_dict(keys, z[0]),
        "at_least": dict(zip(keys, ge.tolist(), strict=True)),
        "p": as_dict(keys, ge / len(z)),
        "shuffle_mean": as_dict(keys, z[1:].mean(0)),
    }


def run(d, p, site, st):
    crow = site == fx.CROW
    labels, matrix = distances(d, p, crow)
    st.update(1, 6)
    out = {}
    if crow:
        for j, stage in enumerate(("juvenile", "adult")):
            for mode, ok in (("matched", d["matched"]), ("detected", d["matched"] | ~d["matched"])):
                keep = ok & (d["age"] == stage)
                choose = lambda keep=keep, **kw: support(
                    d, labels, matrix, keep, match=("sex", "territory"), crow=True, **kw
                )
                z = {str(g): choose(gap=g) for g in TOLERANCES}
                for k in ("pre", "quiet"):
                    z[k] = choose(control=k)
                    z[k + "_all"] = choose(gap=None, control=k)
                out[stage + "_" + mode] = z
            st.update(3 + 2 * j, 6)
    else:
        keep = np.ones(len(d["name"]), bool)
        choose = lambda **kw: support(d, labels, matrix, keep, **kw)
        out = {str(g): choose(gap=g) for g in TOLERANCES}
        for mode in ("same_recording", "near"):
            out[mode] = choose(shared=mode)
        out["pre"] = choose(control="pre")
        out["pre_all"] = choose(control="pre", gap=None)
        out["tree"] = choose(match=("tree",))
        out["tree_all"] = choose(match=("tree",), gap=None)
        st.update(2, 6)
        for k, m in enumerate(("5", "tree")):
            z = shuffle(d, labels, matrix, within=m == "tree")
            obs = out[m]
            assert z["birds"] == obs["all_birds"]
            if z["birds"]:
                assert all(abs(v - obs["filled"][key]) < 1e-10 for key, v in z["score"].items())
            out["shuffle_" + m] = z
            st.update(4 + k, 6)
        z = out["5"]
        b = out["pre"].get("supported", {})
        out["passes"] = bool(
            z["birds"] * 2 >= z["all_birds"]
            and z["supported"]["first"] >= 0.65
            and b.get("first", 0) > b.get("pre", 1)
        )
    st.update(6, 6)
    return out
