"""Can an outside listener pick the audience from a single defense rate?"""

import hashlib
import math
import os
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from dataclasses import dataclass, replace
from itertools import pairwise, product
from pathlib import Path
from statistics import mean, median

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = (
    Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
    / "research"
    / "outside-raven-audience-calls"
)
SHA = "ffe993dcc40238915428dc715e2441059a56a10f4d47905879eda7b2f8742ba7"
CLASSES = ("kin_only", "partner_only", "both", "neither")


@dataclass(frozen=True)
class Attack:
    aggressor: str
    victim: str
    rate: float
    rank: float
    size: int
    kin: int
    partner: int
    near: bool = False
    conflict: bool = False

    @property
    def audience(self):
        return {(1, 0): CLASSES[0], (0, 1): CLASSES[1], (1, 1): CLASSES[2], (0, 0): CLASSES[3]}[
            self.kin, self.partner
        ]

    @property
    def dyad(self):
        return self.aggressor, self.victim


def calls(file):
    """Read just the behavioral observation worksheet."""
    assert hashlib.sha256(file.read_bytes()).hexdigest() == SHA
    with zipfile.ZipFile(file) as z:
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        shared = ET.fromstring(z.read("xl/sharedStrings.xml"))
    rows = []
    for row in sheet.findall(".//{*}row"):
        r = {}
        for c in row.findall("{*}c"):
            v = c.findtext("{*}v")
            if v:
                if c.get("t") == "s":
                    v = "".join(x.text or "" for x in shared[int(v)].findall(".//{*}t"))
                r[c.get("r")[0]] = v
        if r:
            rows.append(r)
    head = rows.pop(0)
    assert [head[k] for k in "ABDEGQST"] == [
        "Dyad",
        "NOCc",
        "AFFIL_AA",
        "REL_CA",
        "Delta_Rank",
        "NOB",
        "NN_REL_C",
        "NN_AFFIL_A",
    ]
    assert len(rows) == len({tuple(sorted(r.items())) for r in rows}) == 103
    birds = defaultdict(set)
    records = []
    for r in rows:
        attacker, caller = r["A"].split("_")
        assert attacker != caller
        for bird, keys in [(attacker, "HIJ"), (caller, "LMN")]:
            birds[bird].add(tuple(r[k] for k in keys))
        assert all(r[k] in ("LB", "SB", "PB") for k in "JN")
        assert all(r[k] in ("0", "1") for k in "CDEFRSTU")
        assert (int(r["P"]) > 0) == (r["E"] == "1")
        a = Attack(
            attacker,
            caller,
            float(r["B"]),
            float(r["G"]),
            int(r["Q"]),
            int(r["E"]),
            int(r["D"]),
            any(int(r[k]) for k in "RSTU"),
            any(int(r[k]) > int(r[m]) for k, m in zip("RSTU", "CEDF", strict=True)),
        )
        assert a.size >= 2 and math.isfinite(a.rank) and a.rate > 0 and math.isfinite(a.rate)
        records.append(a)
    assert len(birds) == 40 and all(len(v) == 1 for v in birds.values())
    assert len({x.dyad for x in records}) == 81
    assert [sum(r.audience == k for r in records) for k in CLASSES] == [44, 46, 9, 4]
    return records


def wc(z):
    return 1.0 if z > 1e-9 else 0.0 if z < -1e-9 else 0.5


def sign_reference(scores):
    """Enumerate one reversal per bird, splitting the list to avoid exponential memory."""
    if not scores:
        return None
    vec = np.array(scores) - 0.5

    def partial(xs):
        return np.array([np.dot(p, xs) for p in product((-1.0, 1.0), repeat=len(xs))])

    split = len(vec) // 2
    a, b = partial(vec[:split]), np.sort(partial(vec[split:]))
    k = int((len(b) - np.searchsorted(b, vec.sum() - a - 1.0e-9)).sum())
    n = len(a) * len(b)
    return {
        "n": len(scores),
        "score": mean(scores),
        "orders": n,
        "at_least": k,
        "p": k / n,
        "above": sum(s > 0.5 + 1e-9 for s in scores),
        "equal": sum(abs(s - 0.5) < 1e-9 for s in scores),
    }


def compare(high, low, match="", field="rate", caliper=None, group_by=None):
    """Each matched stratum gets a vote. Optionally average dyads per bird first."""
    strata = defaultdict(list)
    birds = {}
    for x, y in product(high, low):
        if match and getattr(x, match) != getattr(y, match):
            continue
        if caliper is not None and abs(x.size - y.size) > caliper:
            continue
        key = getattr(x, match) if match else "all"
        z = getattr(x, field) - getattr(y, field)
        strata[key].append(z)
        if group_by:
            birds[key] = getattr(x, group_by)
    diffs = [d for v in strata.values() for d in v]
    by_bird = defaultdict(list)
    for k, v in strata.items():
        by_bird[birds.get(k, k)].append(mean(map(wc, v)))
    scores = [mean(s) for s in by_bird.values()]
    return {
        "comparisons": len(diffs),
        "wins": sum(wc(d) == 1 for d in diffs),
        "ties": sum(wc(d) == 0.5 for d in diffs),
        "strata": len(strata),
        "scores": scores if match else [],
        "raw": mean(map(wc, diffs)) if diffs else None,
        "reference": sign_reference(scores) if match else None,
    }


def split(rows):
    return [[r for r in rows if r.audience == k] for k in CLASSES]


def paired(rows, who="victim", field="rate", caliper=None):
    a, b, *_ = split(rows)
    return compare(a, b, "dyad", field, caliper, who)


def threshold(high, low):
    """Higher rates predict kin-only. Among best training splits take middle observed index."""
    if not high or not low:
        raise ValueError("no support")
    v = sorted(set(high + low))
    cuts = [-math.inf, *[(a + b) / 2 for a, b in pairwise(v)], math.inf]
    scores = [sum(x > t for x in high) * len(low) + sum(x <= t for x in low) * len(high) for t in cuts]
    best = [t for t, s in zip(cuts, scores, strict=True) if s == max(scores)]
    return best[len(best) // 2]


def disjoint(a, b):
    return set(a.dyad).isdisjoint(b.dyad)


def holdout(rows):
    out = {}
    cuts = []
    support = []
    for k, group in zip(CLASSES, split(rows), strict=True):
        decisions = []
        per_bird = defaultdict(list)
        for x in group:
            h, l, *_ = split([y for y in rows if disjoint(x, y)])
            if not h or not l:
                continue
            cut = threshold([y.rate for y in h], [y.rate for y in l])
            support.append([len(h), len(l)])
            cuts.append(cut)
            decisions.append(int(x.rate > cut))
            per_bird[x.victim].append(decisions[-1])
        out[k] = {
            "kin_predictions": sum(decisions),
            "scored": len(decisions),
            "events": len(group),
            "by_victim": mean(mean(v) for v in per_bird.values()) if decisions else None,
        }
    out["balanced"] = 0.5 * (
        out[CLASSES[0]]["kin_predictions"] / out[CLASSES[0]]["scored"]
        + 1
        - out[CLASSES[1]]["kin_predictions"] / out[CLASSES[1]]["scored"]
    )
    out["min_training"] = [min(s[i] for s in support) for i in [0, 1]]
    out["thresholds"] = [min(cuts), median(cuts), max(cuts)]
    return out


def margins(rows):
    contrasts = {}
    for effect in ["kin", "partner"]:
        keep = "partner" if effect == "kin" else "kin"
        for fixed in (None, 0, 1):
            subset = [r for r in rows if fixed is None or getattr(r, keep) == fixed]
            high = [r for r in subset if getattr(r, effect) == int(effect == "kin")]
            low = [r for r in subset if getattr(r, effect) != int(effect == "kin")]
            contrasts[f"{effect}_given_{keep}_{fixed}"] = {
                "n": [len(high), len(low)],
                "all": compare(high, low),
                "victim": compare(high, low, "victim"),
                "dyad": compare(high, low, "dyad", group_by="victim"),
            }
    return contrasts


def components(dyads):
    """Connected components of eligible comparisons, joining birds in either role."""
    blocks = []
    for dyad in dyads:
        connected = [c for c in blocks if not c.isdisjoint(dyad)]
        blocks = [c for c in blocks if c.isdisjoint(dyad)]
        blocks.append(set(dyad).union(*connected))
    return blocks


def reversal(rows):
    h, l, *_ = split(rows)
    pairs = sorted({x.dyad for x in h} & {x.dyad for x in l})
    blocks = components(pairs)
    comp = []
    support = []
    for c in blocks:
        indices = []
        for i, pair in enumerate(pairs):
            if pair[0] not in c:
                continue
            indices.append(i)
            a = [x for x in h if x.dyad == pair]
            b = [x for x in l if x.dyad == pair]
            support.append(
                {
                    "pair": i,
                    "n": [len(a), len(b)],
                    "gap": min(x.rate for x in a) - max(x.rate for x in b),
                    "ratio": min(x.rate for x in a) / max(x.rate for x in b),
                    "mean_difference": mean(x.rate for x in a) - mean(x.rate for x in b),
                    "size_gaps": [x.size - y.size for x, y in product(a, b)],
                }
            )
        comp.append(
            {
                "size": len(c),
                "pairs": indices,
                "score": paired([x for x in rows if x.aggressor in c])["reference"]["score"],
            }
        )
    return {
        "components": comp,
        "pairs": support,
        "reference": sign_reference([c["score"] for c in comp]),
    }


def analyze(rows):
    primary = paired(rows)
    high, low, *_ = split(rows)
    desc = {}
    for k, group in zip(CLASSES, split(rows), strict=True):
        rates = [x.rate for x in group]
        desc[k] = {
            "n": len(rates),
            "range": [min(rates), median(rates), max(rates)],
            "mean": mean(rates),
            "size": mean(x.size for x in group),
            "rank": mean(x.rank for x in group),
        }
    results = {}
    for field in ["rate", "rank", "size"]:
        results[field] = {
            "all": compare(high, low, field=field),
            "same_victim": compare(high, low, "victim", field),
            "same_aggressor": compare(high, low, "aggressor", field),
            "dyad": paired(rows, field=field),
            "similar_size": paired(rows, field=field, caliper=2),
            "same_victim_similar_size": compare(high, low, "victim", field, 2),
        }
    p = primary["reference"]
    return {
        "rates": len({x.rate for x in rows}),
        "rounded_rates": len({round(x.rate, 2) for x in rows}),
        "victims": len({x.victim for x in rows}),
        "aggressors": len({x.aggressor for x in rows}),
        "conflict": sum(x.conflict for x in rows),
        "near": sum(x.near for x in rows),
        "dependence": reversal(rows),
        "rounded": {k: paired([replace(r, rate=round(r.rate, k)) for r in rows]) for k in (0, 1, 2)},
        "descriptive": desc,
        "experiments": results,
        "by_aggressor": paired(rows, "aggressor"),
        "without_close": paired([x for x in rows if not x.near]),
        "without_conflict": paired([x for x in rows if not x.conflict]),
        "transfer": holdout(rows),
        "contrasts": margins(rows),
        "passes": bool(p and p["score"] >= 0.75 and p["n"] >= 5 and p["p"] <= 0.05),
    }
