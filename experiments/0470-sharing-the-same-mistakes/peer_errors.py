import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np
from numba import njit


def data(log, part="all"):
    q = (
        (log["call"] != log["goal"])
        & log["first"]
        & ~log["disputed"]
        & ~np.char.startswith(log["voice"], "Unknown")
    )
    if part != "raw":
        q &= log["keep"]
    if part == "final":
        q &= log["last"]
    if part == "first_half":
        q &= 2 * log["index"] < np.bincount(log["session"])[log["session"]]
    if part == "second_half":
        q &= 2 * log["index"] >= np.bincount(log["session"])[log["session"]]
    vs = {k: v[q] for k, v in log.items()}
    for k in ("box", "voice", "stem"):
        vs[k] = ll.group(vs[k])
    assert len(ll.group(vs["bird"], vs["box"])) == len(vs["bird"])
    for b in np.unique(vs["bird"]):
        assert len(np.unique(vs["box"][vs["bird"] == b])) == 1
    return vs


def blocks(cols, size=6):
    g = ll.group(*cols)
    order = np.argsort(g, kind="stable")
    t = g[order]
    i = np.arange(len(t))
    pos = i - np.maximum.accumulate(np.where(np.r_[True, t[1:] != t[:-1]], i, 0))
    new = pos % size == 0
    return order, np.r_[np.flatnonzero(new), len(t)]


def rows(v, mode):
    s, c, g, b, voc = [v[k] for k in ("stem", "call", "goal", "box", "voice")]
    if mode == "source":
        group = [(g, c, voc), (g, s)]
    elif mode == "file":
        group = [(g, s)]
    elif mode == "other":
        group = [(c, voc), (g, c, voc), (s,), (g, s)]
    else:
        raise ValueError(mode)
    # Add all matches, take out matches in the same box. Then remove
    # the excluded subsets (including their overlap once for 'other').
    codes = []
    signs = []
    for j, cols in enumerate(group):
        sign = 1 if j == 0 or j == 3 else -1
        codes.extend([ll.group(*cols), ll.group(*cols, b)])
        signs.extend([sign, -sign])
    labels = np.array(codes)
    n = np.array([np.bincount(i)[i] for i in codes])
    count = np.array(signs) @ n
    assert (count >= 0).all()
    return labels, np.array(signs), count


@njit(cache=True)
def score(y, start, labels, signs, count, weights, nrep, seed):
    np.random.seed(seed)
    z = y.copy()
    totals = np.empty_like(y)
    pred = np.zeros_like(y)
    stats = np.empty(nrep + 1)
    for j in range(len(start) - 1):
        a, b = start[j], start[j + 1]
        z[a:b] -= z[a:b].sum() / (b - a)
    original = z.copy()
    observed = pred.copy()
    for run in range(nrep + 1):
        if run:
            for j in range(len(start) - 1):
                a, b = start[j], start[j + 1]
                for i in range(b - 1, a, -1):
                    k = np.random.randint(a, i + 1)
                    z[i], z[k] = z[k], z[i]
        pred[:] = 0
        for t in range(len(labels)):
            ids = labels[t]
            totals[:] = 0
            for i in range(len(y)):
                totals[ids[i]] += z[i]
            for i in range(len(y)):
                pred[i] += signs[t] * totals[ids[i]]
        value = 0.0
        for i in range(len(y)):
            pred[i] /= count[i] + 4
            value += pred[i] * z[i] * weights[i]
        if run == 0:
            observed = pred.copy()
        stats[run] = value
    return original, observed, stats


def rank_pairs(s, y, start, bird):
    block = np.repeat(np.arange(len(start) - 1), np.diff(start))
    tally = np.zeros((bird.max() + 1, 3), int)
    for h in range(1, int(np.diff(start).max())):
        ix = np.flatnonzero((block[:-h] == block[h:]) & (y[:-h] != y[h:]))
        delta = (s[ix] - s[ix + h]) * (y[ix] - y[ix + h])
        k = np.sign(np.round(delta, 12)).astype(int)
        np.add.at(tally, (bird[ix], 1 + k), 1)
    n = tally.sum(axis=1)
    ranks = (tally[:, 2] + 0.5 * tally[:, 1]) / np.maximum(n, 1)
    return {
        "pairs": tally.sum(axis=0).tolist(),
        "average_rank": float(ranks[n > 0].mean()),
        "by_listener": ranks.tolist(),
    }


def by(value, labels):
    return (np.bincount(labels, weights=value) / np.maximum(1, np.bincount(labels))).tolist()


def evaluate(v, mode, nrep=0, seed=470, size=6):
    cols = [v["session"], v["call"]]
    if mode == "file":
        cols.append(v["voice"])
    order, start = blocks(cols, size)
    q = {k: w[order] for k, w in v.items()}
    labels, signs, count = rows(q, mode)
    b = q["bird"]
    weights = 1.0 / np.bincount(b)[b] / len(np.unique(b))
    y = (1 - q["peck"]).astype(float)
    z, pred, stats = score(y, start, labels, signs, count, weights, nrep, seed)
    product = pred * z
    result = {
        "trials": len(y),
        "waits": int(y.sum()),
        "with_peers": int((count > 0).sum()),
        "variable_and_supported": int(((z != 0) & (count > 0)).sum()),
        "blocks": len(start) - 1,
        "stat": float(stats[0]),
        "product_per_listener": by(product, b),
        "product_per_foil": by(product, q["call"]),
        "product_per_goal": by(product, q["goal"]),
        "product_per_box": by(product, q["box"]),
        "high_low": [
            [int(w.sum()), int(y[w].sum()), float(z[w].sum() / max(1, w.sum()))]
            for w in (pred < -1e-12, np.abs(pred) <= 1e-12, pred > 1e-12)
        ],
        **rank_pairs(pred, y, start, b),
    }
    assert np.isclose(np.mean(result["product_per_listener"]), stats[0])
    if nrep:
        result.update(
            {
                "draws": nrep,
                "tail": int(np.sum(stats >= stats[0] - 1e-12)),
                "fraction": float(np.mean(stats >= stats[0] - 1e-12)),
                "null_sd": float(stats[1:].std()),
                "null_mean": float(stats[1:].mean()),
            }
        )
    return result


def main(nrep=9999):
    phases = ["Read", "Source", "Filename", "Checks"]
    progress = ll.Run("0470 Shared mistakes across boxes", phases)
    with progress.stage(phases[0]):
        log = ll.cached()
        v = data(log)
    out = {}
    for j, mode in enumerate(("source", "file")):
        with progress.stage(phases[j + 1]):
            r = evaluate(v, mode, nrep, 470 + j)
            out[mode] = r
            print(mode, r["stat"], r["fraction"], r["average_rank"], flush=True)
    with progress.stage(phases[-1]):
        out["other"] = evaluate(v, "other")
        for part in ["final", "first_half", "second_half", "raw"]:
            sub = data(log, part)
            out[part] = {m: evaluate(sub, m) for m in ("source", "file", "other")}
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
