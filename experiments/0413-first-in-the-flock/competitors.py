"""Compare the very first other caller with nearby quiet times."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0412-in-a-flock")]
import directions as f  # isort: skip

from itertools import combinations, permutations

import numpy as np
from numba import njit

et = f.et
BINS, SHIFTS = et.ls.BINS, et.ls.SHIFTS
LO, HI, QUIET = et.LO, et.HI, et.QUIET


@njit(cache=True)
def winner(t, s, i, start, sender, repeat):
    while i < len(t) and not repeat and s[i] == sender:
        i += 1
    if i == len(t) or t[i] - start < LO or t[i] - start > HI:
        return -1
    first = s[i]
    j = i + 1
    while j < len(t) and t[j] == t[i]:
        if (repeat or s[j] != sender) and s[j] != first:
            return -1
        j += 1
    return first


@njit(cache=True)
def match(t, s, size, repeat):
    """For each marked onset and possible listener return n, hit, sum over controls.
    The first available hit is shared across listeners. Matching is listener-specific.
    """
    x = np.zeros((len(t), size, 3), np.int64)
    if len(t) < 2:
        return x
    prev = np.full((len(t), size), -(10**15), np.int64)
    for i in range(1, len(t)):
        prev[i] = prev[i - 1]
        z = s[i - 1]
        if z >= 0:
            prev[i, z] = t[i - 1]
    bins = np.empty(size, np.int64)
    for j in range(1, len(t)):
        now = t[j]
        sender = s[j]
        if sender < 0 or now - t[j - 1] < QUIET or now + HI > t[-1] or t[j + 1] == now:
            continue
        r = winner(t, s, j + 1, now, sender, repeat)
        if r >= 0 and r != sender:
            x[j, r, 1] = 1
        for k in range(size):
            bins[k] = np.searchsorted(BINS, now - prev[j, k], side="right")
        for d in SHIFTS:
            fake = now + d
            if fake < t[0] + QUIET or fake + HI > t[-1]:
                continue
            i = np.searchsorted(t, fake)
            if fake - t[i - 1] < QUIET:
                continue
            r = winner(t, s, i, fake, sender, repeat)
            for k in range(size):
                if k != sender and bins[k] == np.searchsorted(BINS, fake - prev[i, k], side="right"):
                    x[j, k, 0] += 1
                    x[j, k, 2] += int(k == r)
    return x


def table(group, files, include=False, repeat=False):
    by_id = {n: k for k, n in enumerate(group.names)}
    all_x = []
    all_block = []
    all_s = []
    offset = 0
    for marks in files.values():
        events = [
            (m.start, by_id.get(m.name, -1) if m.call else -1)
            for m in marks
            if include or (m.call and m.name in by_id)
        ]
        if not events:
            continue
        t, s = np.array(events, dtype=np.int64).T.copy()
        assert np.all(np.diff(t) >= 0)
        x = match(t, s, group.size, repeat)
        assert np.all(x[:, :, 1].sum(1) <= 1)
        block = offset + (t - t[0]) // et.BLOCK
        offset = block[-1] + 1
        all_x.append(x)
        all_block.append(block)
        all_s.append(s)
    return np.concatenate(all_x), np.concatenate(all_block), np.concatenate(all_s)


def measure(x, block, who, a, b):
    mask = (who == a) & (x[:, b, 0] > 0)
    n, hit, ref = x[mask, b, :].T
    groups = block[mask]
    v = np.bincount(groups)
    y = np.bincount(groups, weights=hit - ref / n)
    r = et.strength(v[v > 0], y[v > 0])
    return {**r, "hits": int(hit.sum()), "ref": float((ref / n).sum())}


def summarize(links):
    est = [d["excess"] for d in links if d["n"] > 0]
    n = sum(d["n"] for d in links)
    return {
        "available": len(est),
        "total": len(links),
        "n": n,
        "excess": float(np.mean(est)) if est else None,
        "pooled": sum(d["hits"] - d["ref"] for d in links) / n if n else None,
        "positive": sum(d["positive"] for d in links),
        "supported": sum(d["lower"] is not None for d in links),
    }


def finch_assign(g, w):
    m = [k for k, z in enumerate(g.sex) if z == "M"]
    f = [k for k, z in enumerate(g.sex) if z == "F"]
    actual = [g.partners[i][0] for i in m]

    def value(p):
        x = [w[a, b]["excess"] for i, j in zip(m, p) for a, b in ((i, j), (j, i))]
        return float(np.mean(x)) if None not in x else None

    all_scores = [value(p) for p in permutations(f)]
    a = value(actual)
    if None in all_scores:
        return None
    return {
        "out_of": len(all_scores),
        "as_high": sum(v >= a - 1e-12 for v in all_scores),
        "mean": float(np.mean(all_scores)),
        "actual": a,
    }


def analyze(group, files, **opts):
    tab = table(group, files, **opts)
    w = {(i, j): measure(*tab, i, j) for i, j in permutations(range(group.size), 2)}
    out = {}
    for m, label in enumerate(["other", "partner"]):
        selected = {(i, j): d for (i, j), d in w.items() if f.hit(group, i, j) == m}
        z = summarize(list(selected.values()))
        z["both"] = sum(
            w[i, j]["positive"] and w[j, i]["positive"]
            for i, j in combinations(range(group.size), 2)
            if (i, j) in selected
        )
        out[label] = z
    out["contrast"] = out["partner"]["excess"] - out["other"]["excess"]
    if group.size == 8:
        out["assign"] = finch_assign(group, w)
        out["alternative"] = summarize(
            [r for (i, j), r in w.items() if group.sex[i] != group.sex[j] and not f.hit(group, i, j)]
        )
    out["directions"] = [{"pair": [i, j], "partner": f.hit(group, i, j), **z} for (i, j), z in w.items()]
    return out
