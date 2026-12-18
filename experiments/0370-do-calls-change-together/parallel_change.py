"""Compare two successive-call events from the same ordered pair in one file."""

from colour import SECOND  # isort: skip

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from location import quality

MEASURES = ("duration", "fine", "envelope", "db", "background")


@dataclass(frozen=True)
class Stratum:
    stem: str
    birds: tuple
    first: np.ndarray
    second: np.ndarray
    mate: bool

    @property
    def n(self):
        return len(self.first)


def exchanges(data, groups, repeat=False, slow=False, floor=50000):
    bins = defaultdict(list)
    table = {}
    for i in range(len(data["start"]) - 1):
        j = i + 1
        s = data["stem"][i]
        if s != data["stem"][j] or data["row"][j] != data["row"][i] + 1:
            continue
        first, last = data["name"][i], data["name"][j]
        if (first == last) != repeat:
            continue
        gap = data["start"][j] - data["end"][i]
        if not (500000 < gap <= 2 * SECOND if slow else floor <= gap <= 500000):
            continue
        bins[s, first, last].append(i)
    for (s, a, b), hits in bins.items():
        if len(hits) < 2:
            continue
        ix = np.array(hits)
        g = groups[int(s[:4])]
        mate = g.names.index(b) in g.partners.get(g.names.index(a), ())
        table[s, a, b] = Stratum(s, (a, b), ix, ix + 1, mate)
    return list(table.values())


def pairs(item, data, mode="main"):
    lo, hi = np.triu_indices(item.n, 1)
    a, c = item.first[lo], item.first[hi]
    b, d = item.second[lo], item.second[hi]
    delay = data["start"][c] - data["start"][a]
    ok = delay >= 5 * SECOND
    if mode == "local":
        ok &= delay <= 60 * SECOND
    elif mode == "distant":
        ok &= delay >= 60 * SECOND
    elif mode == "mic":
        ok &= (data["mic"][a] == data["mic"][c]) & (data["mic"][b] == data["mic"][d])
    elif mode == "position":
        for u, v in ((a, c), (b, d)):
            delta = quality(data["peaks"], u, v)
            ok &= (delta >= 0) & (delta <= 24)
    elif mode == "unique":
        q = data["quiet"][np.stack([a, b, c, d], axis=1)]
        ok &= (q.min(1) >= 0) & (np.diff(np.sort(q, axis=1), axis=1) > 0).all(1)
    elif mode != "main":
        raise KeyError(mode)
    return lo[ok], hi[ok]


def alignment(x, i, j, k, l):
    v = x[i] - x[k]
    w = x[j] - x[l]
    dot = v * w if v.ndim == 1 else np.einsum("ij,ij->i", v, w)
    return 0.5 + 0.5 * np.sign(dot)


def rotated(item, x, lo, hi):
    """Each row is the sum for one cyclic assignment of second calls."""
    a, c = item.first[lo], item.first[hi]
    return np.array(
        [
            alignment(x, a, q[lo], c, q[hi]).sum()
            for q in (np.roll(item.second, k) for k in range(item.n))
        ]
    )


def draw(daily, all_days, subset, rng, n=20000):
    x = np.zeros((n, 2))
    for y in subset:
        days = all_days[y]
        rows = np.array([daily.get(d, (0.0, 0.0)) for d in days], float)
        x += rng.multinomial(len(days), np.full(len(days), 1 / len(days)), n) @ rows
    totals = np.array([v for k, v in daily.items() if k[:4] in subset]).sum(0)
    use = x[:, 1] > 0
    if not use.any():
        return {"score": None}
    return {
        "score": float(totals[0] / totals[1]),
        "dates": int(sum(k[:4] in subset for k in daily)),
        "date_interval": np.quantile(x[use, 0] / x[use, 1], [0.025, 0.975]).tolist(),
        "nonempty": int(use.sum()),
    }


def analyze(data, items, all_days, mode="main", tests=False, fields=MEASURES, perms=19999):
    out = {}
    for name in fields:
        rng = np.random.default_rng(370)
        dx = np.asarray(data[name], float)
        daily = defaultdict(lambda: np.zeros(2))
        shifts = np.zeros(perms)
        tested = tests and name in ("duration", "fine")
        distinct = set()
        calls = set()
        available = set()
        comparisons = strata = 0
        for item in items:
            lo, hi = pairs(item, data, mode)
            if name == "background":
                idx = np.array([item.first[lo], item.second[lo], item.first[hi], item.second[hi]])
                keep = (data["quiet"][idx] >= 0).all(0)
                lo, hi = lo[keep], hi[keep]
            if not len(lo):
                continue
            if tested:
                values = rotated(item, dx, lo, hi)
                shifts += rng.choice(values, size=perms) / (item.n - 1)
                actual = values[0]
            else:
                actual = alignment(
                    dx, item.first[lo], item.second[lo], item.first[hi], item.second[hi]
                ).sum()
            daily[str(item.stem[:8])] += np.array([actual, len(lo)]) / (item.n - 1)
            used = np.unique(np.r_[lo, hi])
            distinct.update(item.first[used])
            calls.update(item.first[used])
            calls.update(item.second[used])
            available.add(item.birds)
            strata += 1
            comparisons += len(lo)
        if not daily:
            out[name] = {"exchanges": 0, "score": None}
            continue
        result = draw(daily, all_days, tuple(all_days), rng)
        result.update(
            {
                "exchanges": len(distinct),
                "calls": len(calls),
                "ordered_pairs": len(available),
                "strata": strata,
                "comparisons": comparisons,
            }
        )
        result["colonies"] = {y: draw(daily, all_days, [y], rng) for y in all_days}
        if tested:
            null = shifts / sum(v[1] for v in daily.values())
            z = result["score"]
            lower = (1 + np.sum(null <= z + 1e-11)) / (1 + perms)
            upper = (1 + np.sum(null >= z - 1e-11)) / (1 + perms)
            result["p"] = float(min(1.0, 2 * min(lower, upper)))
            result["rotation_mean"] = float(null.mean())
            result["rotation_interval"] = np.quantile(null, [0.025, 0.975]).tolist()
        out[name] = result
    if tests:
        corrected = 0.0
        for name, n in zip(sorted(("duration", "fine"), key=lambda k: out[k].get("p", 1)), [2, 1]):
            row = out[name]
            if row["score"] is None:
                row["meets_development"] = False
                continue
            corrected = max(corrected, min(1.0, n * row["p"]))
            row["holm"] = corrected
            sign = np.sign(row["score"] - 0.5)
            same = all(
                v["score"] is not None and (v["score"] - 0.5) * sign > 0
                for v in row["colonies"].values()
            )
            row["meets_development"] = bool(
                corrected <= 0.05
                and abs(row["score"] - 0.5) >= 0.05
                and same
                and min((v - 0.5) * sign for v in row["date_interval"]) > 0
                and row["exchanges"] >= 100
                and row["ordered_pairs"] >= 10
                and row["dates"] >= 6
            )
    return out
