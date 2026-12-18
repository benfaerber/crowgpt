import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0477-the-erased-calendar"))
import erased as er  # isort: skip

import json
from math import factorial

import numpy as np
from numba import njit
from scipy.stats import hypergeom

fe = er.fe


@njit(nogil=True, cache=True)
def alternatives(x, win):
    """Best path without each winning adjacency in a single exhaustive pass."""
    n = len(x)
    ix = np.zeros((n, n), np.int64)
    for i in range(1, n):
        ix[win[i - 1], win[i]] = 1 << (i - 1)
    val = np.full(n - 1, -np.inf)
    alt = np.zeros((n - 1, n), np.int64)
    cutoff = -np.inf
    unvisited = np.empty(n + 1, np.int64)
    todo = np.empty(n + 1, np.int64)
    missing = np.empty(n + 1, np.int64)
    scores = np.zeros(n + 1)
    path = np.empty(n, np.int64)
    bonus = np.zeros((n, n))
    bit_index = np.zeros(1 << n, np.int64)
    for i in range(n):
        bit_index[1 << i] = i
    missing[0] = (1 << (n - 1)) - 1
    unvisited[0] = todo[0] = (1 << n) - 1
    depth = cnt = 0
    while depth >= 0:
        pick = todo[depth]
        if not pick:
            depth -= 1
            continue
        bit = pick & -pick
        cur = bit_index[bit]
        todo[depth] ^= bit
        path[depth] = cur
        lost = missing[depth]
        if depth:
            lost &= ~ix[path[depth - 1], cur]
        total = scores[depth] + bonus[depth, cur]
        if depth == n - 1:
            cnt += 1
            if total > cutoff + 1.0e-12 and lost:
                while lost:
                    key = lost & -lost
                    lost ^= key
                    j = bit_index[key]
                    if total > val[j] + 1.0e-12:
                        val[j] = total
                        for l in range(n):
                            alt[j, l] = path[l]
                cutoff = val.min()
        else:
            mask = unvisited[depth] ^ bit
            unvisited[depth + 1] = todo[depth + 1] = mask
            scores[depth + 1] = total
            missing[depth + 1] = lost
            while mask:
                other = mask & -mask
                mask ^= other
                k = bit_index[other]
                bonus[depth + 1, k] = x[k, cur] + 0.5 * bonus[depth, k]
            depth += 1
    return val, alt, cnt


def individual(m):
    y = fe.center(m)
    p = fe.decode(m)
    pred = np.array(p["order"])
    prev = fe.decode(m, 0.0)["order"]
    score = fe.score(y, pred)
    alt, routes, n = alternatives(y, pred)
    assert n == factorial(len(m)) and np.max(alt) <= score + 1.0e-10
    rank = np.argsort(pred)
    for i, q in enumerate(routes):
        pos = np.argsort(q)
        assert pos[pred[i + 1]] != pos[pred[i]] + 1 and abs(fe.score(y, q) - alt[i]) < 1e-10
    before = np.argsort(prev)[pred]
    return {
        "n": n,
        "score": score,
        "p": pred,
        "dif": score - alt,
        "orders": rank[routes],
        "raw": m[pred[1:], pred[:-1]],
        "centered": y[pred[1:], pred[:-1]],
        "common": np.diff(before) == 1,
    }


def compare(x, y):
    if y.all() or not y.any():
        return None
    sign = np.sign(np.round(x[y, None] - x[~y], 12))
    return float(0.5 + 0.5 * sign.mean())


def order(x):
    return np.argsort(-np.round(x, 12), kind="stable")


def summary(rows, key):
    ranks = np.zeros(10, int)
    by = []
    auc = []
    dx = np.array([1.0])
    for r in rows:
        y = np.array(r["correct"])
        x = np.array(r[key])
        h = y[order(x)]
        ranks[: len(h)] += h
        by.append(int(h[:4].sum()))
        v = compare(x, y)
        if v is not None:
            auc.append(v)
        dx = np.convolve(dx, hypergeom.pmf(np.arange(5), len(y), int(y.sum()), 4))
    a = sum(by)
    assert np.isclose(dx.sum(), 1)
    top = order(np.concatenate([r[key] for r in rows]))[:48]
    pooled = np.concatenate([r["correct"] for r in rows])[top]
    return {
        "by_listener": by,
        "ranks": ranks.tolist(),
        "top_two": int(ranks[:2].sum()),
        "top_four": a,
        "pooled_four": int(pooled.sum()),
        "auc": auc,
        "mean_auc": float(np.mean(auc)),
        "expected": float(np.arange(len(dx)) @ dx),
        "tail": float(dx[a:].sum()),
    }


def assess(ids, dates, fits):
    check = json.loads((er.HERE / "results.json").read_text())["primary"]["by_listener"]
    rows = []
    for i, v in sorted(fits.items()):
        # The 10-task listener can be missing any one of 11 labels.
        decode = {tag: j for j, tag in enumerate(dates[i])}
        seq = np.array([decode[k] for k in ids[i][v["p"]]])
        assert len(dates[i]) == len(seq)
        assert check[i]["sequence"] == (seq + 1).tolist() and abs(check[i]["best"] - v["score"]) < 1e-10
        correct = np.diff(seq) == 1
        row = {k: v[k].tolist() for k in ("raw", "centered", "dif", "orders", "common")}
        row.update({"correct": correct.tolist(), "sequence": (seq + 1).tolist(), "score": v["score"]})
        rows.append(row)
    summaries = {k: summary(rows, k) for k in ("dif", "raw", "centered")}
    same = np.concatenate([r["common"] for r in rows])
    hit = np.concatenate([r["correct"] for r in rows])
    return {
        "summary": summaries,
        "shared": [int(hit[same].sum()), int(same.sum())],
        "other": [int(hit[~same].sum()), int((~same).sum())],
        "rows": rows,
    }


def main():
    phases = ["Error rates", "Exhaustive alternatives", "Compare"]
    run = er.ll.Run("0484 Which calendar links to trust", phases)
    with run.stage(phases[0]):
        a = er.ll.cached()
        ids, jobs = er.designs(a)
        todo = {i: (x,) for (tag, i), (x, d) in jobs.items() if tag == "primary"}
        individual(np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]))
    with run.stage(phases[1]) as progress:
        fits = er.threaded(individual, todo, progress)
    with run.stage(phases[2]):
        out = assess(ids, er.actual(a), fits)
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
        return out
