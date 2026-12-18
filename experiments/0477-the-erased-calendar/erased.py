import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from math import comb

import from_errors as fe
import numpy as np


def rates(log):
    keep = log["keep"] & log["last"] & (log["goal"] != log["call"])
    key = (log["bird"] * 11 + log["goal"]) * 11 + log["call"]

    def counted(mask):
        return np.bincount(key[mask], minlength=12 * 121).reshape(12, 11, 11)

    n = counted(keep)
    w = counted(keep & (log["peck"] == 0))
    return np.divide(w, n, where=n > 0, out=np.full(n.shape, np.nan))


def actual(log):
    mask = (log["index"] == 0) & log["last"]
    out = {}
    for b in range(12):
        q = mask & (log["bird"] == b)
        d = log["day"][q]
        out[b] = log["goal"][q][np.argsort(d)]
    return out


def designs(log):
    z = rates(log)
    rng = np.random.default_rng(477)
    rng_ix = {}
    box = ll.group(log["box"])
    which = np.array([box[log["bird"] == i][0] for i in range(12)])
    tasks = {}
    for i, m in enumerate(z):
        ids = rng.permutation(np.flatnonzero(np.isfinite(m).any(1)))
        rng_ix[i] = ids
        peer = z[which != which[i]]
        base = np.nansum(peer, axis=0) / np.maximum(1, np.isfinite(peer).sum(0))
        a = m[np.ix_(ids, ids)]
        assert np.isnan(a).sum() == len(a)
        for tag, r, decay in [
            ("primary", a, 0.5),
            ("symmetric", (a + a.T) / 2, 0.5),
            ("adjusted", a - base[np.ix_(ids, ids)], 0.5),
            ("previous", a, 0.0),
        ]:
            tasks[tag, i] = (r, decay)
    return rng_ix, tasks


def assess(job, pred, order):
    r, decay = job
    x = fe.center(r)
    obs = fe.score(x, order, decay)
    # A separate pass for the rank, after blind decoding.
    best, _, n, ties, above, equal = fe.search(x, decay, obs)
    assert best.tolist() == pred["order"] and n == pred["examined"] and equal >= 1
    assert sorted(order) == list(range(len(x)))
    p = np.argsort(order)[best]
    hits = int((np.diff(p) == 1).sum())
    right = int(np.triu(p[:, None] < p[None, :], 1).sum())
    d = fe.adjacency(len(x))
    return {
        "n": len(x),
        "examined": n,
        "sequence": (p + 1).tolist(),
        "hits": hits,
        "pairs": right,
        "error": float(abs(p - np.arange(len(x))).mean()),
        "top_ties": ties,
        "exact": bool(hits == len(x) - 1),
        "chance_at_least": float(d[hits:].sum()),
        "best": pred["score"],
        "true": obs,
        "above": above,
        "equal": equal,
        "true_rank": above + 1,
        "fraction": (above + equal) / n,
    }


def combine(recs):
    nlinks = sum(r["n"] - 1 for r in recs)
    npairs = sum(comb(r["n"], 2) for r in recs)
    hits = sum(r["hits"] for r in recs)
    pairs = sum(r["pairs"] for r in recs)
    dl = dp = np.array([1.0])
    for r in recs:
        dl = np.convolve(dl, fe.adjacency(r["n"]))
        dp = np.convolve(dp, fe.concordance(r["n"]))
    return {
        "links": nlinks,
        "hits": hits,
        "expected": float(np.arange(len(dl)) @ dl),
        "chance_at_least": float(dl[hits:].sum()),
        "pairs": npairs,
        "right": pairs,
        "order_accuracy": pairs / npairs,
        "pair_tail": float(dp[pairs:].sum()),
        "mean_positions": float(np.mean([r["error"] for r in recs])),
        "whole": sum(r["exact"] for r in recs),
        "top_01": sum(r["fraction"] <= 0.01 for r in recs),
        "orders": sum(r["examined"] for r in recs),
        "by_listener": recs,
    }


def threaded(fn, args, stage):
    out = {}
    with ThreadPoolExecutor(4) as pool:
        tasks = {pool.submit(fn, *a): k for k, a in args.items()}
        for i, c in enumerate(as_completed(tasks)):
            out[tasks[c]] = c.result()
            stage.update(i + 1, len(tasks))
    return out


def main():
    phases = ["Erase", "Decode", "Rank"]
    prog = ll.Run("0477 Rebuild erased schedules", phases)
    with prog.stage("Erase"):
        log = ll.cached()
        ids, jobs = designs(log)
        fe.decode(np.ones((3, 3)))
    with prog.stage("Decode") as stage:
        pred = threaded(fe.decode, jobs, stage)
    with prog.stage("Rank") as stage:
        dates = actual(log)
        order = {i: np.array([list(ids[i]).index(k) for k in dt]) for i, dt in dates.items()}
        args = {k: (job, pred[k], order[k[1]]) for k, job in jobs.items()}
        results = threaded(assess, args, stage)
        out = {
            tag: combine([results[tag, i] for i in range(12)])
            for tag in ("primary", "symmetric", "adjusted", "previous")
        }
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
