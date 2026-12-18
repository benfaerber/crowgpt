"""Fixed 0415 timing profile, requiring a change of bird audience and playback type."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import play_series as ps  # isort: skip

from itertools import permutations

import numpy as np

li = ps.li

ORDER = np.array(list(permutations(range(6))))
METHODS = ("main", "from150", "from250", "fine", "coarse", "count", "median", "fraction")


def pool(rows, window="full"):
    return np.concatenate([s.times[window] for s in rows]) if rows else np.empty(0, dtype=int)


def inside(delays):
    return delays[(delays >= 100000) & (delays <= 800000)]


def profile(v, method="main"):
    u = inside(v)
    if method == "count":
        return np.array([len(u)], float)
    if method == "fraction":
        return np.array([len(u) / len(v) if len(v) else np.nan])
    if method == "median":
        return np.array([np.median(u) if len(u) else np.nan])
    if method not in METHODS:
        raise ValueError(method)
    return li.transform({"main": u}, method)


def distance(ref, queries):
    """Keys are never passed to the comparison."""
    d = np.linalg.norm(np.asarray(queries)[:, None, :] - np.asarray(ref)[None, :, :], axis=2)
    return np.where(np.isfinite(d), d, 1e100)


def null(matrix):
    return matrix[np.arange(6), ORDER].mean(1)


def tail(z):
    a = int((z >= z.flat[0] - 1.0e-10).sum())
    return {"score": float(z.flat[0]), "arrangements": z.size, "at_least": a, "p": a / z.size}


def summarize(z):
    f, m = z["female"], z["male"]
    return {
        "female": tail(f),
        "male": tail(m),
        "pooled": tail((f + m) * 0.5),
        "independent": tail((f[:, None] + m[None, :]) * 0.5),
    }


def tables(series, sex, reverse=False, same=False, enroll="all", query="all"):
    start, end = (2, 1) if reverse else (1, 2)
    a = [s for s in series if s.sex == sex and s.day == start and chosen(s, enroll)]
    b = [s for s in series if s.sex == sex and s.day == end and chosen(s, query)]

    def group(rows):
        return [[s for s in rows if s.listener == i] for i in range(6)]

    for kind in ps.TYPES[sex]:
        x = [s for s in a if (s.kind == kind) == same]
        y = [s for s in b if s.kind == kind]
        if not same:
            assert not {f for s in x for f in s.files} & {f for s in y for f in s.files}
        yield kind, group(x), group(y)


def chosen(s, select):
    if select == "all":
        return True
    if select == "mate":
        return s.relation == "mate"
    if select == "other":
        return s.relation != "mate"
    raise ValueError(select)


def one_sex(series, sex, method="main", detail=False, **option):
    entries = []
    records = []
    sizes = []
    for kind, x, y in tables(series, sex, **option):
        a, b = [list(map(pool, mat)) for mat in (x, y)]
        u, v = [np.array([len(inside(t)) for t in vals]) for vals in (a, b)]
        ref, query = [[profile(row, method) for row in vals] for vals in (a, b)]
        d = distance(ref, query)
        z = li.score_matrix(d)
        entries.append(z)
        sizes.append(v)
        if detail:
            records.append(
                {
                    "type": kind,
                    "enroll": u.tolist(),
                    "query": v.tolist(),
                    "sets": [len(ls) for ls in y],
                    "true_rank": np.diag(z["rank"]).tolist(),
                    "first": np.diag(z["top1"]).tolist(),
                    "decision": [np.flatnonzero(row > 0).tolist() for row in z["top1"]],
                }
            )
    by = {k: np.mean([z[k] for z in entries], axis=0) for k in entries[0]}
    out = {k: float(np.diag(m).mean()) for k, m in by.items()}
    out.update(
        queries=len(entries) * 6,
        empty=int((np.asarray(sizes) == 0).sum()),
        bird_rank=np.diag(by["wins"]).tolist(),
    )
    if detail:
        out.update(groups=records, confusion=(by["top1"] * len(entries)).tolist())
        # Restrict only by query counts, without changing eligibility of competing identities.
        keep = np.asarray(sizes) >= 25
        scores = np.stack([v["wins"] for v in entries])
        support = keep.sum(0)
        valid = support > 0
        mat = np.sum(scores * keep[:, :, None], axis=0) / np.maximum(support[:, None], 1)
        out["at_least_25"] = {
            "queries": int(keep.sum()),
            "birds": int(valid.sum()),
            "score": float(np.diag(mat)[valid].mean()),
        }
    z = null(by["wins"])
    assert abs(z.mean() - 0.5) < 1.0e-10
    return out, z


def test(series, **kwargs):
    parts = {}
    z = {}
    for sex in ps.TYPES:
        parts[sex], z[sex] = one_sex(series, sex, **kwargs)
    return {
        **parts,
        "reference": summarize(z),
        "top1": float(np.mean([v["top1"] for v in parts.values()])),
        "top3": float(np.mean([v["top3"] for v in parts.values()])),
    }


def main(series):
    checks = {k: {"method": k, "detail": k == "main"} for k in METHODS}
    checks.update(
        {
            "same": {"same": True},
            "reverse": {"reverse": True},
            "from_mate": {"enroll": "mate", "query": "other"},
            "to_mate": {"enroll": "other", "query": "mate"},
        }
    )
    out = {k: test(series, **kw) for k, kw in checks.items()}
    z = out["main"]["reference"]["pooled"]
    out["passes"] = z["score"] >= 0.65 and z["p"] <= 0.05
    return out
