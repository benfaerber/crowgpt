"""Hold eligibility fixed and move only the measurement clock."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0197-interrupted-runs"))
from catalog import MAIN, rows
from catalog import OUT as CACHE
from turns import compare, estimates, groups, sample, save, summary

OUT = CACHE.parent / HERE.name
KEYS = [
    "onset",
    "center",
    "peak",
    "end",
    "width_change",
    "last_width",
    "next_width",
    "previous",
    "next",
    "late",
    "early",
    "phase",
    "level_change",
    "onset_minus_end",
]
__all__ = ["MAIN", "save"]


def data():
    return [r for i in range(2) for ext in [False, True] for r in rows(i, ext)]


def clocks(triple):
    x = np.array(triple)
    return np.stack([x[:, 0], (x[:, 0] + x[:, 1]) / 2, x[:, 2], x[:, 1]], axis=1)


def residual(triple):
    return np.diff(clocks(triple), n=2, axis=0)[0] * 10


def measure(w, r, events, second=False):
    a = r["a"]
    triple = [events[a - r["pace"]], events[a], events[a + r["wait"]]]
    d = residual(triple)
    w1 = triple[1][1] - a
    w2 = triple[2][1] - triple[2][0]
    extra = [
        (w2 - w1) * 10,
        w1 * 10,
        w2 * 10,
        r["pace"] * 10,
        r["wait"] * 10,
        d[0] > 100,
        d[0] < -100,
        w["entry"] / r["pace"],
        triple[2][3] - triple[1][3],
        d[0] - d[3],
    ]
    return np.r_[d, extra]


def build(records, quality=-3.5, coverage=0.3, **opt):
    sig = sample(records, quality=quality, coverage=coverage)
    lookup = {r["id"]: r for r in records}
    lookup2 = {r["id"]: v for r, v in sig}
    matches = compare(sig, **opt)
    for m in matches:
        row = lookup[m["id"]]
        m["half"] = row["half"]
        side = m["side"]
        q = m["q"]
        b = q["a"] + q["entry"]
        v = row["streams"][1 - side]
        hit = next(e for e in v["spans"] if e[0] == b)
        m["b_end"] = hit[1]
        m["relative"] = hit[3] - q["level"]
        events = {e[0]: e for e in row["streams"][side]["spans"]}
        times = [t for t, l in lookup2[row["id"]][side]]
        for r in [q] + m["refs"]:
            i = times.index(r["a"])
            if r["wait"] <= 120:
                r["clocks"] = measure(q, r, events).tolist()
                if r["ordinal"] >= 3:
                    r["two"] = 10 * (r["wait"] - (r["a"] - times[i - 2]) / 2)
    return matches


def paired(m):
    if "clocks" not in m["q"]:
        return
    refs = [r["clocks"] for r in m["refs"] if "clocks" in r]
    if refs:
        return np.stack([m["q"]["clocks"], np.mean(refs, 0)])


def two(m):
    if "two" not in m["q"]:
        return
    refs = [r["two"] for r in m["refs"] if "two" in r]
    if refs:
        return np.array([[m["q"]["two"]], [np.mean(refs)]])


def concise(matches, func=paired, keys=KEYS):
    found = groups(matches, func)
    if not found:
        return {"contributors": 0}
    z = np.stack(list(found.values()))
    d = z[:, 0, 0] - z[:, 1, 0]
    keep = [m for m in matches if m["refs"] and func(m) is not None]
    stats = estimates(found, keys)
    out = {
        "n": len(keep),
        "files": len({r["id"] for r in keep}),
        "contributors": len(d),
        "stats": stats,
        "median": np.median(d),
        "positive": int(sum(d > 0)),
        "negative": int(sum(d < 0)),
        "distribution": np.percentile(d, [0, 10, 25, 50, 75, 90, 100]).tolist(),
    }
    if len(d) > 1:
        loo = (d.sum() - d) / (len(d) - 1)
        out["leave_one_range"] = [loo.min(), loo.max()]
    return out


def variants(matches):
    return {
        "both": concise(matches),
        "all": summary(matches),
        "two": concise(matches, two, ["onset"]),
        "before_beat": concise(
            [r for r in matches if r["b_end"] <= r["q"]["a"] + r["q"]["pace"] - 6]
        ),
        "at_beat": concise(
            [r for r in matches if r["b_end"] > r["q"]["a"] + r["q"]["pace"] - 6]
        ),
    }
