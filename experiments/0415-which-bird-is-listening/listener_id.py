"""Identify an enrolled bird from when it starts answering another stream."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0400-which-way"),
    str(HERE.parent / "0410-time-to-evidence"),
]
import arrow_audit as audit  # isort: skip
import excess_time as et  # isort: skip

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

PASSIVE = ("random", "fixed", "yoked")
MODEL = ("interactive", "random_choice")
VARIANTS = (
    "main",
    "median",
    "fraction",
    "calls",
    "own",
    "reverse",
    "from150",
    "from250",
    "fine",
    "coarse",
    "all",
)
DRAWS = 99999


@dataclass(frozen=True)
class Row:
    session: int
    mode: str
    person: int
    data: dict
    side: int


def charts(t, s, g):
    """All segments are time-sorted. Prevent crossing any segment boundary."""
    start, end = et.split(g)
    assert np.all(np.diff(g) >= 0)
    assert np.all((np.diff(t) >= 0) | (np.diff(g) > 0))
    span = int((t[end - 1] - t[start]).sum())
    last = np.repeat(t[end - 1], end - start)
    covered = t + et.HI <= last
    unique = (
        np.r_[True, (np.diff(t) > 0) | (np.diff(g) > 0)]
        & np.r_[(np.diff(t) > 0) | (np.diff(g) > 0), True]
    )
    eligible = covered & unique
    quiet = eligible & np.r_[False, (np.diff(t) >= et.QUIET) & (np.diff(g) == 0)]
    pair = []
    for r in (0, 1):
        ii = np.flatnonzero(s == r)
        jj = np.flatnonzero(eligible & (s != r))
        k = np.searchsorted(ii, jj)
        keep = k < len(ii)
        jj = jj[keep]
        kk = ii[k[keep]]
        lag = t[kk] - t[jj]
        ok = (g[kk] == g[jj]) & (lag >= et.LO) & (lag <= et.HI)
        own = np.diff(t[ii])
        within = (np.diff(g[ii]) == 0) & (own >= et.LO) & (own <= et.HI)
        pair.append(
            {
                "main": lag[ok & quiet[jj]],
                "all": lag[ok],
                "own": own[within],
                "n": int((quiet & (s != r)).sum()),
                "calls": len(ii),
                "span": span,
            }
        )
    for i in (0, 1):
        pair[i]["reverse"] = pair[1 - i]["main"]
    return pair


def pool(rows):
    if not rows:
        raise ValueError("Empty reference")
    return {
        k: np.concatenate([r[k] for r in rows])
        if isinstance(rows[0][k], np.ndarray)
        else sum(r[k] for r in rows)
        for k in rows[0]
    }


def read():
    design, ids, paths, _ = audit.sd.load()
    book = audit.c.sheets(audit.c.SOURCE / "design.xlsx")
    dates = {int(z["A"]): int(z["D"]) for z in book["Live"][1:]}
    dates.update({int(z["B"].removeprefix("Pair")): int(z["E"]) for z in book["Playbacks"][1:]})
    people = sorted({who for _, p in design.values() for who in p})
    assert len(people) == 21
    assert max(t for k, t in dates.items() if k <= 26) < min(t for k, t in dates.items() if k > 26)
    rows = []
    for k, path in sorted(paths.items()):
        mode, names = design[k]
        with np.load(path, allow_pickle=False) as f:
            pair = charts(f["t"], f["side"], f["segment"])
            order = f["names"].tolist()
        for who in names:
            side = order.index(who)
            assert k <= 40 or ids[k] == side
            rows.append(Row(k, mode, people.index(who), pair[side], side))
    return rows


def enroll(rows):
    grouped = defaultdict(list)
    queries = []
    for row in rows:
        if row.session <= 26:
            grouped[row.person].append(row.data)
        else:
            queries.append(row)
    assert set(grouped) == set(range(21))
    return [pool(grouped[i]) for i in range(21)], queries


def transform(d, method):
    if method == "calls":
        return np.array([d["calls"] * 3.6e9 / d["span"] if d["span"] else np.nan])
    if method == "fraction":
        return np.array([len(d["main"]) / d["n"] if d["n"] else np.nan])
    if method == "median":
        return np.array([np.median(d["main"]) if len(d["main"]) else np.nan])
    v = d[method] if method in ("own", "reverse", "all") else d["main"]
    low = {"from150": 150, "from250": 250}.get(method, 100)
    width = {"fine": 25, "coarse": 100}.get(method, 50)
    bins = np.arange(low, 801, width) * 1000
    counts = np.histogram(v, bins)[0]
    sm = np.convolve(np.pad(counts, 1, "symmetric"), [1, 2, 1], "valid")
    if not sm.sum():
        return np.full(len(sm), np.nan)
    return np.sqrt(sm / sm.sum())


def distances(ref, q, method):
    if method not in VARIANTS:
        raise ValueError(method)
    a = np.stack([transform(d, method) for d in ref])
    b = np.stack([transform(x.data, method) for x in q])
    dis = np.linalg.norm(a[None, :, :] - b[:, None, :], axis=2)
    return np.where(np.isfinite(dis), dis, 1e100)


def score_matrix(d):
    """All possible names, all unique trials. Divide top k among ties."""
    diff = d[:, None, :] - d[:, :, None]
    better = (diff < -1e-12).sum(-1)
    tied = (np.abs(diff) <= 1e-12).sum(-1)
    rank = 1 + better + (tied - 1) * 0.5
    return {
        "wins": 1 - (rank - 1) / (d.shape[1] - 1),
        "rank": rank,
        "top1": np.clip((1 - better) / tied, 0.0, 1.0),
        "top3": np.clip((3 - better) / tied, 0.0, 1.0),
    }


def aggregate(y, a):
    names = np.unique(y)
    return np.stack([a[y == k].mean(axis=0) for k in names])


def random_p(by, birds, seed):
    """Keep one identity assignment across all test appearances of a bird."""
    rng = np.random.default_rng(seed)
    idx = np.arange(len(by))
    actual = by[idx, birds].mean()
    hits = 0
    for z in range(0, DRAWS, 10000):
        order = birds[rng.random((min(10000, DRAWS - z), len(birds))).argsort(1)]
        x = by[idx, order].mean(1)
        hits += int((x >= actual - 1e-12).sum())
    return {"p": (hits + 1) / (DRAWS + 1), "null_mean": float(by[:, birds].mean())}


def assess(q, dist, test=False, details=False):
    y = np.array([r.person for r in q])
    people = np.unique(y)
    idx = np.arange(len(people))
    mat = score_matrix(dist)
    selected = {k: aggregate(y, a)[idx, people] for k, a in mat.items()}
    out = {
        "birds": len(people),
        "queries": len(q),
        "candidates": dist.shape[1],
        **{k: float(v.mean()) for k, v in selected.items()},
        "median_rank": float(np.median(selected["rank"])),
        "top1_trials": float(mat["top1"][np.arange(len(y)), y].sum()),
        "top3_trials": float(mat["top3"][np.arange(len(y)), y].sum()),
        "restricted": float(aggregate(y, score_matrix(dist[:, people])["wins"]).trace() / len(people)),
        "ahead": int((selected["wins"] > 0.5).sum()),
    }
    if test:
        out.update(random_p(aggregate(y, mat["wins"]), people, 415))
    if details:
        out["by_bird"] = selected["wins"].tolist()
        out["ranks"] = [
            {
                "session": r.session,
                "listener": r.person,
                "rank": float(mat["rank"][i, r.person]),
                "replies": len(r.data["main"]),
            }
            for i, r in enumerate(q)
        ]
    return out


def run(rows):
    reference, q = enroll(rows)
    sets = {"passive": PASSIVE, "responsive": MODEL, **{k: (k,) for k in (*PASSIVE, *MODEL, "live")}}
    out = {"enrolled": [len(a["main"]) for a in reference], "panels": {}}
    for key, modes in sets.items():
        test = [x for x in q if x.mode in modes]
        out["panels"][key] = {
            method: assess(
                test,
                distances(reference, test, method),
                test=method == "main" or key == "passive",
                details=method == "main",
            )
            for method in VARIANTS
        }
    r = out["panels"]["passive"]["main"]
    out["passes"] = r["wins"] >= 0.65 and r["birds"] >= 10 and r["p"] <= 0.05
    return out
