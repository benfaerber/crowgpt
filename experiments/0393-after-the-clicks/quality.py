"""Join local focal labels to coda times, then build matched response questions."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0388-between-the-beats")]
import codas as c  # isort: skip

import csv
import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

import numpy as np

CHECK = "2033d4a9eb7a008ce369b613d637b365f704a9b4295db989204623f019d90f22"


@dataclass(frozen=True)
class Observation:
    day: int
    tag: str
    bout: int
    kind: str
    time: float
    duration: float
    category: int
    switch: int
    before: bool
    after: bool
    early: bool
    together: bool
    end_margin: bool
    start_margin: bool


def lookup(table):
    path = c.ROOT / "focal.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != CHECK:
        raise ValueError("Check the measurement table")
    with path.open(newline="") as stream:
        labels = list(csv.DictReader(stream))
    index = {r["codaNUM2018"]: r for r in table}
    assert len(index) == len(table)
    codes = {}
    n = 0
    for mark in labels:
        for role in ("prev", ""):
            idx = mark[role + "codanum"]
            code = mark[role + "handvcat"]
            r = index[idx]
            assert r["Whale"] == "1" and r["Name"] == mark["whale"]
            assert code in ("a", "i")
            key = r["Tag"], int(r["Bout"]), float(r["TsTo"])
            n += int(key in codes)
            assert codes.setdefault(key, (int(code == "a"), r["guy_coda_type"])) == (
                int(code == "a"),
                r["guy_coda_type"],
            )
    return codes, {"adjacencies": len(labels), "consistent_repeats": n, "distinct": len(codes)}


def observed(bout, idx, tag, flag, other, margin, change):
    a = bout.voices[1][idx]
    code, kind = flag
    return Observation(
        bout.day,
        tag,
        bout.idx,
        kind,
        a.t,
        a.duration,
        code,
        change,
        any(a.t - 2 <= t < a.t for t in other),
        any(a.end < t <= a.end + 2 for t in other),
        any(a.t < t <= a.t + 2 for t in other),
        any(abs(t - a.t) <= 1 for t in other),
        a.end + 2 <= margin,
        a.t >= bout.start + 2,
    )


def samples():
    bouts, _, _ = c.load()
    table = c.read("later.csv")
    codes, audit = lookup(table)
    ordered = sorted({(r["Tag"], int(r["Bout"])) for r in table})
    counts = Counter()
    obs = []
    for b in bouts:
        tag, num = ordered[b.idx]
        other = [x.t for v, seq in b.voices.items() if v != 1 for x in seq if x.ok]
        margin = max(x.t for seq in b.voices.values() for x in seq)
        serie = b.voices.get(1, ())
        for i, m in enumerate(serie):
            flag = codes.get((tag, num, m.t))
            if not flag:
                continue
            counts["labelled"] += 1
            assert b.day != 0
            if not m.ok:
                continue
            counts["admissible"] += 1
            if len(b.voices) < 2:
                continue
            counts["other_voice"] += 1
            change = -1
            if i and c.valid(serie[i - 1], m):
                last = codes.get((tag, num, serie[i - 1].t))
                if last is not None:
                    change = int(last[0] != flag[0])
            item = observed(b, i, tag, flag, other, margin, change)
            counts["margin"] += int(item.end_margin)
            obs.append(item)
    assert counts["labelled"] == audit["distinct"]
    return obs, audit | dict(counts)


def strata(
    items,
    measure="after",
    switch=False,
    no_type=False,
    no_bout=False,
    no_margin=False,
    close=False,
    prior=False,
):
    data = defaultdict(list)
    for r in items:
        if switch and r.switch < 0:
            continue
        if not no_margin:
            if not r.end_margin and measure != "before":
                continue
            if (prior or measure == "before") and not r.start_margin:
                continue
        block = r.tag if no_bout else r.bout
        key = (r.day, block, None if no_type else r.kind)
        data[key].append(r)
    for key, rows in sorted(data.items()):
        rows.sort(key=lambda r: r.time)
        code = np.array([r.switch if switch else r.category for r in rows])
        if len(set(code)) < 2:
            continue
        m, n = np.where((code[:, None] == 1) & (code[None, :] == 0))
        if close or prior:
            use = np.array(
                [
                    (not close or abs(rows[i].duration - rows[j].duration) <= 0.1)
                    and (not prior or rows[i].before == rows[j].before)
                    for i, j in zip(m, n, strict=True)
                ]
            )
            m, n = m[use], n[use]
        if not len(m):
            continue
        y = np.array([getattr(r, measure) for r in rows], float)
        yield key, rows, code, y, m, n


def signs(x):
    a = np.array(x)
    sign = np.array(list(product([-1, 1], repeat=len(a))))
    obs = abs(a.sum())
    return float((np.abs(sign @ a) >= obs - 1e-12).mean())


def aggregate(blocks, values):
    # Average over types then bouts (or tags for the relaxed check).
    dates = defaultdict(lambda: defaultdict(list))
    for (key, *_), v in zip(blocks, values, strict=True):
        day, unit, _ = key
        dates[day][unit].append(v)
    return np.stack(
        [np.mean([np.mean(w, axis=0) for w in units.values()], axis=0) for units in dates.values()]
    )


def summary(items, **kwargs):
    g = list(strata(items, **kwargs))
    if not g:
        return {"n": 0, "passes": False}
    data = [(y[m].mean(), y[n].mean()) for key, rows, code, y, m, n in g]
    rates = aggregate(g, data)
    p, r = rates.T
    v = c.evidence(p - r, 393)
    v["p"] = signs(p - r)
    n = sum(len(set(x) | set(z)) for key, rows, code, y, x, z in g)
    info = {
        "n": n,
        "dates": sorted({key[0] for key, *_ in g}),
        "strata": len(g),
        "bouts": len({r.bout for key, rows, code, y, m, n1 in g for r in rows}),
        "contrasts": sum(len(a[-1]) for a in g),
        "rates": rates.mean(0).tolist(),
        "effect": v,
    }
    if not kwargs.get("close") and not kwargs.get("prior"):
        info["by_class"] = [
            [
                int(sum(y[code == k].sum() for key, rows, code, y, m, n in g)),
                sum(int((code == k).sum()) for key, rows, code, y, m, n in g),
            ]
            for k in [1, 0]
        ]
        info["rotation_p"] = rotate(g, v["mean"])
    info["passes"] = (
        v["n"] >= 6 and abs(v["mean"]) >= 0.1 and v["p"] <= 0.05 and info.get("rotation_p", 1) <= 0.05
    )
    return info


def rotate(blocks, actual, n=19999):
    rng = np.random.default_rng(3930)
    vals = []
    for _, _, code, y, m, k in blocks:
        draws = np.array([np.roll(y, j) for j in range(len(y))])
        d = draws[:, m].mean(axis=1) - draws[:, k].mean(axis=1)
        vals.append(d[rng.integers(len(d), size=n)])
    avg = aggregate(blocks, vals).mean(0)
    return float((1 + (abs(avg) >= abs(actual) - 1e-12).sum()) / (n + 1))


def power(items, n=2000):
    """Give one category a planted advantage on a common stratum baseline."""
    blocks = list(strata(items))
    if not blocks:
        return {}
    rng = np.random.default_rng(3931)
    simulations = {}
    for gap in (0.1, 0.2, 0.3):
        sign = np.repeat([-1, 1], n // 2)
        vals = []
        for _, _, code, y, m, k in blocks:
            mid = np.clip(y.mean(), gap / 2, 1 - gap / 2)
            rates = mid + (code[None, :] - 0.5) * (gap * sign[:, None])
            simulated = (rng.random(rates.shape) < rates).astype(float)
            vals.append(simulated[:, m].mean(1) - simulated[:, k].mean(1))
        result = aggregate(blocks, vals)
        flips = np.array(list(product([-1, 1], repeat=len(result))))
        count = np.zeros(n, int)
        for start in range(0, n, 200):
            x = result[:, start : start + 200]
            count[start : start + len(x.T)] = (np.abs(flips @ x) >= np.abs(x.sum(0)) - 1e-12).sum(0)
        simulations[str(gap)] = {
            "draws": n,
            "detect": float(((count / len(flips) <= 0.05) & (result.mean(0) * sign > 0)).mean()),
        }
    return simulations
