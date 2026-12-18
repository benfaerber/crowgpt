"""Compare daily median call durations for one caller and two recipients."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0382-two-callers-two-listeners"))
import quartets as q  # isort: skip

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import combinations

import numpy as np


@dataclass(frozen=True)
class Record:
    call: q.Call
    length: float
    group: str
    sex: str
    birth: int
    adult: bool


def sample():
    notes, _ = q.inputs()
    certain = [v for v in notes if v.certain]
    seen = {z.ix for sets in q.crossed(certain).values() for row in sets for z in row}
    seen |= {i for sets in q.repeated(certain).values() for row in sets for cells in row for i in cells}
    used = [z for z in certain if z.ix in seen]
    who = {z.caller for z in used}
    raw = q.table("observational")
    data = [raw[k] for k in sorted(raw)]
    out = []
    identities = defaultdict(set)
    for z in certain:
        r = data[z.ix]
        date = datetime.strptime(z.date, "%m/%d/%Y").date()
        birth = date.toordinal() - int(r["Elicitor1Age"])
        identities[z.receiver].add((birth, r["Elicitor1Sex"]))
        if z.caller in who:
            continue
        out.append(
            Record(
                z,
                float(r["end"]) - float(r["start"]),
                r["CallerGrp"],
                r["Elicitor1Sex"],
                birth,
                r["ElicitorBinAge"] == "adult",
            )
        )
    assert all(len(x) == 1 for x in identities.values())
    assert (len(seen), len(who), len(out)) == (40, 11, 335)
    return out, {v.date for v in used}, {v.receiver for v in used}


def contrast(a, b, common=False):
    hits = []
    for day, x in a.items():
        for other, y in b.items():
            if common and day != other:
                continue
            hits.append([0.5 + 0.5 * np.sign(x - y), np.log(x / y)])
    return np.mean(hits, axis=0) if hits else None


def compare(rows, gap=2190, same_sex=False, common=False, permute=None):
    pool = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    born, sex, groups = {}, {}, {}
    for v in rows:
        z = v.call
        pool[z.caller, z.context][z.receiver][z.date].append(v.length)
        born[z.receiver] = v.birth
        sex[z.receiver] = v.sex
        if z.caller in groups and groups[z.caller] != v.group:
            raise ValueError("Group changed")
        groups[z.caller] = v.group
    callers = defaultdict(list)
    null = defaultdict(list)
    pairs = 0
    for (u, context), r in sorted(pool.items()):
        ids = sorted(r, key=lambda v: (-born[v], v))
        selected = [
            (i, j)
            for i, j in combinations(range(len(ids)), 2)
            if born[ids[i]] - born[ids[j]] >= gap
            and (not same_sex or sex[ids[i]] == sex[ids[j]] in ("M", "F"))
        ]
        if not selected:
            continue
        daily = [{d: float(np.median(v)) for d, v in r[k].items()} for k in ids]
        scores = [contrast(daily[i], daily[j], common) for i, j in selected]
        scores = [s for s in scores if s is not None]
        if not scores:
            continue
        pairs += len(scores)
        callers[u].append(np.mean(scores, axis=0))
        if permute is not None:
            rng, n = permute
            assert not common
            m = np.array([[contrast(a, b)[0] for b in daily] for a in daily])
            idx = rng.random((n, len(ids))).argsort(1)
            i, j = np.array(selected).T
            null[u].append(m[idx[:, i], idx[:, j]].mean(1))
    if not callers:
        return {"pairs": 0, "callers": 0}, None
    v = np.array([np.mean(a, axis=0) for a in callers.values()])
    g = np.array([groups[u] for u in callers])
    n_groups = len(set(g))
    report = {
        "callers": len(callers),
        "groups": n_groups,
        "pairs": pairs,
        "strata": sum(map(len, callers.values())),
        "mean": float(v[:, 0].mean()),
        "log_ratio": float(v[:, 1].mean()),
        "above": int((v[:, 0] > 0.5).sum()),
        "ties": int((v[:, 0] == 0.5).sum()),
    }
    rand = np.mean([np.mean(z, axis=0) for z in null.values()], 0) if null else None
    return report, (v, g, rand)


def resample(values, group, rng):
    labels, index = np.unique(group, return_inverse=True)
    n = len(labels)
    w = rng.multinomial(n, np.ones(n) / n, 20000)[:, index]
    v = (w @ values) / w.sum(1, keepdims=True)
    return {
        "score": np.quantile(v[:, 0], [0.025, 0.975]).tolist(),
        "log_ratio": np.quantile(v[:, 1], [0.025, 0.975]).tolist(),
    }
