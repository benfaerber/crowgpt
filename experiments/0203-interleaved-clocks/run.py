"""Quantify relative phase for two visible start sequences."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0201-independent-overlaps"))
from reading import read, save, series


def train(t):
    if not t:
        return []
    i = 1
    while i < len(t) and 30 <= t[i] - t[i - 1] <= 110:
        i += 1
    return t[:i]


def detail(a, b):
    ix = np.searchsorted(a, b, side="right") - 1
    ok = (ix >= 0) & (ix < len(a) - 1)
    t = np.array(b)[ok]
    j = ix[ok]
    d = np.diff(a)
    phase = (t - np.array(a)[j]) / d[j]
    current = 0
    best = 0
    prev = -2
    for k, p in zip(j, phase):
        current = (current + 1 if k == prev + 1 else 1) if 0.25 <= p <= 0.75 else 0
        best = max(best, current)
        prev = k
    return {
        "n": len(j),
        "phase": phase.tolist(),
        "longest": best,
        "tempo_gap_ms": 10 * abs(np.mean(np.diff(b)) - np.mean(d)),
        "dev_ms": float(10 * np.mean(abs(phase - 0.5) * d[j])) if len(j) else None,
    }


def solo(a, b, r, controls, exact):
    # Retain every eligible solo with the same or at least the observed length.
    g = [
        (s, train([x for x, y in s["spans"]]))
        for s in controls
        if s["date"] != r["date"] and s["bird"] in r["birds"]
    ]
    vals = []
    for s, t in g:
        if len(t) < len(b) or (exact and len(t) != len(b)):
            continue
        z = detail(a, np.array(t[: len(b)]) - t[0] + b[0])
        vals.append((z["longest"] >= 3, z["tempo_gap_ms"], s["bird"]))
    if not vals:
        return {}
    return {
        "n": len(vals),
        "both": len({v[2] for v in vals}) == 2,
        "three": np.mean([v[0] for v in vals]),
        "gap_ms": np.mean([v[1] for v in vals]),
    }


def main():
    first, extra, _ = series()
    out = {}
    for kind in ["real", "mix"]:
        groups = []
        for r in read():
            if r["kind"] != kind or r["quality"] not in "CW":
                continue
            a, b = train(r["x"]), train(r["y"])
            if min(len(a), len(b)) < 3:
                continue
            m = detail(a, b)
            if m["n"] < 2:
                continue
            z = m | {"name": r["name"], "quality": r["quality"], "a": a, "b": b}
            g = [detail(a, np.array(b) - b[0] + t) for t in range(a[0], a[-1])]
            same = [q for q in g if q["n"] == m["n"]]
            z["shift_three"] = np.mean([q["longest"] >= 3 for q in same])
            if kind == "real":
                for exact in [True, False]:
                    z["solo_exact" if exact else "solo_any"] = solo(
                        a, b, r, first + extra, exact
                    )
            print(
                kind,
                r["name"],
                r["quality"],
                np.round(m["phase"], 2),
                m["longest"],
                round(m["tempo_gap_ms"]),
                round(z["shift_three"], 3),
                z.get("solo_exact", {}).get("three"),
            )
            groups.append(z)
        out[kind] = groups
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
