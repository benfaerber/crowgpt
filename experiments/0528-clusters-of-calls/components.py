import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

sys.path.insert(0, str(HERE.parent / "0527-keeping-one-call"))
import keep_call as kc  # isort: skip
from collections import Counter


def groups(entries, gap=20):
    end = None
    out = []
    for row in sorted(entries):
        a, b = row[:2]
        if end is None or a - end >= gap:
            end = b
            out.append([])
        out[-1].append(row)
        end = max(b, end)
    return out


def pool(a, b, include_missing):
    marks = co.index(a, b)
    idx = {co.ident(r): (i, r["id"]) for i, r in enumerate(a + b)}
    files = []
    for entries in marks.values():
        z = []
        for x in entries:
            if x in idx:
                i, who = idx[x]
            elif include_missing:
                i, who = -1, str(x)
            else:
                continue
            z.append((round(1000 * x[2]), round(1000 * x[3]), x[1], who, i))
        files.append(z)
    return files


def select(cluster, mode="component", late=False):
    def rank(q):
        a, b, _c, s, _i = q
        return a - b, -a if late else a, s

    if mode == "component":
        return [min(cluster, key=rank)]

    def conflict(x, y):
        return min(x[1], y[1]) - max(x[0], y[0]) > -20

    keep = []
    for x in sorted(cluster, key=rank):
        if mode == "greedy":
            others = keep
        elif mode == "direct":
            others = cluster
        else:
            raise ValueError(mode)
        if not any(conflict(x, y) and rank(y) < rank(x) for y in others):
            keep.append(x)
    return keep


def audit(a, b, include_missing):
    files = pool(a, b, include_missing)
    chunks = [c for f in files for c in groups(f)]
    n = len(a) + len(b)
    actual = np.arange(n) >= len(a)
    alone = sum(len(g) == 1 for g in chunks)
    sizes = Counter(len(g) for g in chunks)
    n_keep = Counter(sum(0 <= q[-1] < len(a) for q in g) for g in chunks)
    z = {
        "parts": len(chunks),
        "alone": alone,
        "sizes": dict(sorted(sizes.items())),
        "kept_per_part": dict(sorted(n_keep.items())),
    }
    for method in ["component", "greedy", "direct"]:
        for late in [False, True]:
            chosen = [x[-1] for group in chunks for x in select(group, method, late) if x[-1] >= 0]
            pred = np.ones(n, bool)
            pred[chosen] = False
            z[method + ("_late" if late else "")] = kc.confusion(actual, pred)
    return z


def main():
    a, b = co.tables()
    with Run("0528 Chained exclusions", ["compare"]).stage("compare") as st:
        out = {}
        for i, key in enumerate(["focal", "also_partner"]):
            out[key] = audit(a, b, bool(i))
            st.update(i + 1, 2)
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
