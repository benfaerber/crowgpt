"""Weight all trials within a youngster, then the two youngsters in each cohort."""

from collections import defaultdict

import numpy as np
import pulse_edge as edge

SPECS = ("main", "history", "code_one", "row_a", "row_b", "later", "extra", "uninterrupted")
GROUPS = {"inside": (-np.inf, 0), "early": (0, 2000), "later": (2000, 5000)}
OUTCOMES = edge.COLUMNS[:8] + ("starts_next",)


def groups_mean(data):
    cohort = []
    for family in range(5):
        row = edge.comp.equal_variants([data[family, t] for t in range(2)])
        cohort.append(row if row is not None else np.full((2, len(edge.COLUMNS)), np.nan))
    return np.array(cohort)


def tabulate(trials, lo, hi, kind="main", full=False):
    eligible = defaultdict(list)
    raw = defaultdict(list)
    count = 0
    for m in trials:
        if not (lo <= m.case.lag < hi):
            continue
        ix = m.indices(kind)
        if ix is None:
            continue
        k = m.s.family, m.s.children[0]
        raw[k].append([m.real, m.real])
        if not len(ix):
            continue
        count += len(ix)
        eligible[k].append(np.stack([m.real, m.other[ix].mean(0)]))
    idx = [(g, t) for g in range(5) for t in (0, 1)]

    def info(x):
        return [len(x[u]) for u in idx]

    num = info(eligible)
    possible = info(raw)
    out = {"eligible": sum(possible), "cases": sum(num), "per_young": num, "pairs": count}
    if not sum(num):
        return out

    def clean(y):
        return [None if np.isnan(a) else float(a) for a in y]

    z = groups_mean(eligible)
    agg = np.nanmean(z, axis=0)
    for i, name in enumerate(edge.COLUMNS):
        a, b = agg[:, i]
        if not full and name not in OUTCOMES:
            continue
        out[name] = {"real": float(a), "control": float(b), "change": float(a - b)}
        if name in ("five", "ten", "parent_ten", "from_onset"):
            out[name]["cohorts"] = clean(z[:, 0, i] - z[:, 1, i])
    if full:
        out["unmatched_and_matched"] = {
            "per_young": possible,
            **dict(zip(edge.COLUMNS, np.nanmean(groups_mean(raw), axis=0)[0].tolist())),
        }
    return out


def diff(by, k):
    inside = by["inside"]
    late = by["later"]
    if not all(k in r for r in (inside, late)):
        return {}
    changes = [
        b - a
        for a, b in zip(inside[k]["cohorts"], late[k]["cohorts"])
        if a is not None and b is not None
    ]
    if not changes:
        return {}
    return {
        "contrast": float(np.mean(changes)),
        "cohorts": changes,
        "p_higher": edge.comp.flip(-np.array(changes)),
    }


def summarize(trials, kind):
    groups = {
        key: tabulate(trials, *bounds, kind, full=kind == "main") for key, bounds in GROUPS.items()
    }
    out = {k: diff(groups, k) for k in ("five", "ten", "from_onset")}
    return {**groups, "comparison": out}


def cutoff(trials, w):
    return {
        key: tabulate(trials, *bounds, full=True)
        for key, bounds in (("before", (-w, 0)), ("after", (0, w)))
    }
