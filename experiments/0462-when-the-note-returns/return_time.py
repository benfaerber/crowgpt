"""Do delayed takeoffs follow the change in interval of a duplicated call?"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0461-before-the-repeat")]
import alarm_window as aw  # isort: skip
import numpy as np

st = aw.st

from collections import Counter
from dataclasses import dataclass
from itertools import combinations_with_replacement

TYPES = ("Aerial", "Seet")
GRID = sorted(combinations_with_replacement(range(0, 1001, 10), 2), key=lambda x: (x[1] - x[0], x[0]))
EXPLORE = (120, 260)
GAPS = (50, 500)


@dataclass(frozen=True)
class Pair:
    focal: int
    kind: str
    a: aw.Seen
    b: aw.Seen
    ia: int
    ib: int
    date_ok: bool

    def outcome(self, key):
        return getattr(self.a, key), getattr(self.b, key)


def read():
    calls, bad, audit = aw.trials()
    assert all(v == [6] * 4 for v in audit["order_without_control"].values())
    data = st.sheets()[0]
    order = {q["D"].lower(): int(q["C"]) for q in data}
    pairs = []
    tracks = {(r["D"].lower(), r["F"]): r["G"] for r in data}
    for bird, z in sorted(calls.items(), key=lambda kv: order[kv[0]]):
        positions = sorted(q.position for key, q in z.items() if key != "Rosella")
        for kind in TYPES:
            left, right = [f"{kind} {n}" for n in GAPS]
            a, b = z[left], z[right]
            assert (
                tracks[bird, left].replace("50ms", "").lower()
                == tracks[bird, right].replace("500ms", "").lower()
            )
            assert a.track == b.track and a.place == b.place and a.name == b.name
            pairs.append(
                Pair(
                    order[bird],
                    kind,
                    a,
                    b,
                    positions.index(a.position),
                    positions.index(b.position),
                    bird not in bad,
                )
            )
    return pairs


def cumulative(pairs, key):
    """Score through 0, 10, ..., 1000. Column zero is a sentinel preceding 0."""
    row = np.zeros((len(pairs), 102), int)
    for i, p in enumerate(pairs):
        for j, t in enumerate(p.outcome(key)):
            if t is None:
                continue
            for k, gap in enumerate(GAPS):
                d = t - gap
                if 0 <= d <= 1000:
                    assert d % 10 == 0
                    row[i, 1 + d // 10] += 1 if j == k else -1
    return row.cumsum(1)


def grid(pairs, key="flee", windows=GRID):
    c = cumulative(pairs, key)
    x, y = np.array(windows).T
    return c[:, 1 + y // 10] - c[:, x // 10]


def summary(pairs, s):
    units = [p.a.place for p in pairs]
    z = st.signed(s, units)
    z["sum"] = int(sum(s))
    z["listeners"] = len({p.focal for p, v in zip(pairs, s, strict=True) if v != 0})
    z["losses"] = len(s) - z["wins"] - z["ties"]
    z["moving_units"] = len({g for i, g in enumerate(units) if s[i] != 0})
    return z


def groups(pairs, s, scale=False):
    places = np.array([p.a.place for p in pairs])
    kind = np.array([p.kind for p in pairs])
    units = np.unique(places)
    g = (places[None, :] == units[:, None]).astype(float)
    if scale:
        g /= g.sum(1, keepdims=True)
    cols = []
    for t in (*TYPES, "both"):
        use = (kind == t) | (t == "both")
        if scale and t != "both":
            cols.append((2 * g[:, use]) @ s[use])
        else:
            cols.append(g[:, use] @ s[use])
    return np.column_stack(cols)


def scale_columns(x):
    n = np.sqrt((x**2).sum(0))
    return np.divide(x, n, out=np.zeros_like(x, dtype=float), where=n > 0)


def winner(z):
    i = int(np.argmax(z >= z.max() - 1e-10))
    if len(z) == len(GRID):
        return {"type": "both", "window": GRID[i], "value": float(z[i])}
    return {
        "type": (*TYPES, "both")[i // len(GRID)],
        "window": GRID[i % len(GRID)],
        "value": float(z[i]),
    }


def sign_reference(pairs, s):
    v = groups(pairs, s)
    weights = groups(pairs, s, True)
    variants = {"studentized": scale_columns(v), "raw": v, "equal": scale_columns(weights)}
    observed = {k: winner(z.sum(0)) for k, z in variants.items()}
    # Different edges of a window often produce the same vector. Preserve its maximum once.
    mats = {k: np.unique(a.T, axis=0).T for k, a in variants.items()}
    n = len(v)
    total = 2**n
    ge = Counter()
    fixed = GRID.index(EXPLORE)
    sub = v[:, [i * len(GRID) + fixed for i in range(3)]]
    raw_tail = np.zeros(3, int)
    for start in range(0, total, 2048):
        bits = np.arange(start, min(total, start + 2048))[:, None]
        signs = (1 - 2 * ((bits >> np.arange(n)) & 1)).astype(float)
        for k, a in mats.items():
            maxima = (signs @ a).max(1)
            ge[k] += int(np.sum(maxima >= observed[k]["value"] - 1e-10))
        raw_tail += ((signs @ sub) >= sub.sum(0)).sum(0)
    for k, r in observed.items():
        r.update(at_least=ge[k], p=ge[k] / total, distinct=mats[k].shape[1])
    return {
        "orders": total,
        "windows": len(GRID),
        "search": observed,
        "fixed_tail": {k: int(v) for k, v in zip((*TYPES, "both"), raw_tail, strict=True)},
    }


def legal(pairs, values):
    """Count legal reassignments exactly. State is change of three short-gap position counts plus signed sum."""
    states = Counter({(0, 0, 0, 0): 1})
    for p, s in zip(pairs, values, strict=True):
        step = [int(p.ib == i) - int(p.ia == i) for i in range(3)]
        x, y, z = step
        more = Counter()
        for (i, j, k, t), n in states.items():
            more[i, j, k, t + int(s)] += n
            more[i + x, j + y, k + z, t - int(s)] += n
        states = more
    hist = Counter({t: v for (i, j, k, t), v in states.items() if i == j == k == 0})
    assert hist[int(sum(values))] > 0
    return hist


def constrained(pairs, s):
    hist = Counter({0: 1})
    by = {}
    for k in (*TYPES, "both"):
        mask = np.array([p.kind == k or k == "both" for p in pairs])
        if k != "both":
            h = legal([p for p in pairs if p.kind == k], s[mask])
            both = Counter()
            for i, n in h.items():
                for j, m in hist.items():
                    both[i + j] += n * m
            hist = both
        else:
            h = hist
        obs = int(sum(s[mask]))
        top = sum(n for i, n in h.items() if i >= obs)
        by[k] = {
            "score": obs,
            "arrangements": sum(h.values()),
            "at_least": top,
            "tail": top / sum(h.values()),
        }
    return by


def cross(pairs, s):
    places = np.array([p.a.place for p in pairs])
    tracks = np.array([p.a.track for p in pairs])
    outcomes = []
    tests = []
    for j in range(0, len(pairs), 2):
        # Both test stimuli are excluded. Nothing from the focal territory is used.
        assert pairs[j].focal == pairs[j + 1].focal
        kept = (places != places[j]) & ~np.isin(tracks, tracks[j : j + 2])
        remaining = [p for p, ok in zip(pairs, kept, strict=True) if ok]
        values = groups(remaining, s[kept])[:, -len(GRID) :]
        found = winner(scale_columns(values).sum(0))
        k = GRID.index(found["window"])
        outcomes.extend(s[j : j + 2, k])
        tests.append(
            {"window": found["window"], "training": len(remaining), "scores": s[j : j + 2, k].tolist()}
        )
    descriptive = summary(pairs, outcomes)
    # Predictions use overlapping training data. A fixed-score sign test here is invalid.
    for k in ("at_least", "arrangements", "tail"):
        del descriptive[k]
    return {"overall": descriptive, "choices": tests}


def check(pairs, key, window):
    t = grid(pairs, key, [window])[:, 0]
    inside = lambda value, gap: value is not None and window[0] <= value - gap <= window[1]
    by = {}
    for k in (*TYPES, "both"):
        mask = [i for i, r in enumerate(pairs) if k == "both" or k == r.kind]
        keep = [pairs[i] for i in mask]
        matches = [[sum(inside(p.outcome(key)[i], gap) for p in keep) for gap in GAPS] for i in range(2)]
        by[k] = {**summary(keep, t[mask]), "counts": matches}
    return by


def run(pairs, stg):
    s = grid(pairs)
    f = s[:, GRID.index(EXPLORE)]
    result = {"reference": sign_reference(pairs, s), "order": constrained(pairs, f)}
    result["conditional_followup"] = conditional_search(pairs, s)
    stg.update(1, 4)
    result["fixed"] = check(pairs, "flee", EXPLORE)
    result["selected"] = {
        k: check(pairs, "flee", v["window"]) for k, v in result["reference"]["search"].items()
    }
    result["initial"] = check(pairs, "time", EXPLORE)
    result["both_flights"] = check([p for p in pairs if None not in p.outcome("flee")], "flee", EXPLORE)
    result["order_ok"] = check([p for p in pairs if p.date_ok], "flee", EXPLORE)
    result["early"] = check([p for p in pairs if p.ia < p.ib], "flee", EXPLORE)
    result["late"] = check([p for p in pairs if p.ia > p.ib], "flee", EXPLORE)
    result["minus_frame"] = check(pairs, "flee", (100, 240))
    result["plus_frame"] = check(pairs, "flee", (140, 280))
    stg.update(2, 4)
    result["omit_one"] = [
        check([p for p in pairs if p.a.track != k], "flee", EXPLORE)["both"]["sum"]
        for k in sorted({p.a.track for p in pairs})
    ]
    result["cross"] = cross(pairs, s)
    stg.update(3, 4)
    result["paired_values"] = [
        [p.focal, p.kind, p.a.time, p.b.time, p.a.flee, p.b.flee, p.ia, p.ib, int(m)]
        for p, m in zip(pairs, f, strict=True)
    ]
    study2 = st.sheets()[1]
    result["followup"] = {
        label: sorted(st.ms(r["N"]) for r in study2 if r["G"] == label and r["N"] != "NA")
        for label in ("rosella", "seet")
    }
    stg.update(4, 4)
    return result


def assignments(pairs):
    """Enumerate balanced order reassignments by matching sums from two halves."""
    edges = np.array([[int(p.ib == k) - int(p.ia == k) for k in range(3)] for p in pairs])

    def halves(t):
        bits = ((np.arange(1 << len(t))[:, None] >> np.arange(len(t))) & 1).astype(np.int8)
        return bits, bits @ t

    ix = len(pairs) // 2
    a, u = halves(edges[:ix])
    b, v = halves(edges[ix:])
    bins = {}
    for i, t in enumerate(v):
        bins.setdefault(tuple(t), []).append(i)
    matches = [(i, j) for i, t in enumerate(u) for j in bins.get(tuple(-t), [])]
    ii, jj = np.array(matches).T
    return 1 - 2 * np.column_stack([a[ii], b[jj]])


def conditional_search(pairs, s, n=99999):
    """Post-hoc audit of the entire search conditional on the observed treatment positions."""
    rng = np.random.default_rng(462)
    signs = np.empty((n + 1, len(pairs)), np.int8)
    signs[0] = 1
    for kind in TYPES:
        use = np.array([p.kind == kind for p in pairs])
        legal_flips = assignments([p for p in pairs if p.kind == kind])
        expected = legal([p for p in pairs if p.kind == kind], s[use, GRID.index(EXPLORE)])
        assert len(legal_flips) == sum(expected.values())
        assert Counter(legal_flips @ s[use, GRID.index(EXPLORE)]) == expected
        signs[1:, use] = legal_flips[rng.integers(len(legal_flips), size=n)]
    # Drop duplicate windows only when each pair contributes exactly the same vector.
    columns = np.unique(
        np.column_stack([s * (np.array([p.kind == k for p in pairs])[:, None]) for k in TYPES] + [s]).T,
        axis=0,
    ).T
    active = np.any(columns != 0, axis=0)
    x = columns[:, active].astype(float)
    # Squared norm after summation in territory, with a recalculation inside each reassignment.
    same = np.array([p.a.place for p in pairs])
    i, j = np.where(np.triu(same[:, None] == same[None, :], 1))
    q = x[i] * x[j] * 2
    diag = (x * x).sum(0)
    high = np.empty((n + 1, 2))
    for start in range(0, len(signs), 1024):
        block = signs[start : start + 1024].astype(float)
        numer = block @ x
        denom = np.sqrt(np.maximum(0, diag + (block[:, i] * block[:, j]) @ q))
        t = np.divide(numer, denom, out=np.zeros_like(numer), where=denom > 0)
        high[start : start + len(block)] = np.stack([t.max(1), numer.max(1)], axis=1)
    assert np.isclose(high[0, 0], scale_columns(groups(pairs, s)).sum(0).max())
    ge = (high >= high[0] - 1.0e-10).sum(0)
    return {
        "assignments": len(signs),
        "unique_vectors": x.shape[1],
        "maxima": high[0].tolist(),
        "at_least": ge.tolist(),
        "p": (ge / len(signs)).tolist(),
    }
