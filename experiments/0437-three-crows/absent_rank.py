"""Restrict both interventions to ranks present in both throughout."""

import csv
import hashlib
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
from collections import Counter
from itertools import product
from math import log1p

SOURCE = DATA / "research" / "outside-large-billed-crow-removal"
TABLES = {
    "calls": "fab6e4a7c4cc7777df970daa97497a5b2ffbf0e5bd4a30c96b255c4de4e92a50",
    "aggression": "dc791a710f73026630cc87e7352fc53ca45d6273c170dce286270b1dd37da556",
    "preening": "bb7bfd46afdd465b8c58f9ded69c0a0c5e3831272ecc325d3c92e2e814fec49a",
}
PUBLISHED = {"calls": [863, 350], "aggression": [608, 1137], "preening": [150, 56]}
RANKS = (2, 4, 5)
PHASES = ("pre", "removal", "rejoin")
MONTHS = ("JULY", "NOVEMBER", "JANUARY")
CONDITIONS = {"first_ranked_removal": 1, "third_ranked_removal": 3}
BLOCKS = list(product("AB", MONTHS))
MATCH = [k for k in BLOCKS if k != ("A", "NOVEMBER")]
COUNT = "Total_Number_of_Behaviour"


def direction(i, j, tag):
    if i == j:
        return False
    assert tag in ("dom to sub", "sub to dom")
    return (i < j) == (tag == "dom to sub")


def clean(rows, ranks, network):
    valid = {}
    discarded = 0
    groups = Counter()
    for row in rows:
        flock, month, session, away = (
            row["GROUP"],
            row["EXPERIMENT_MONTH"],
            row["SESSION"],
            CONDITIONS[row["CONDITION"]],
        )
        rank = int(row["RANK"])
        n = int(row[COUNT])
        assert ranks[flock, row["ID"]] == rank and rank != away and n >= 0
        groups[flock] += n
        recipient = 0
        if network:
            recipient = ranks[flock, row["RECIPIENT"]]
            assert recipient != away
            if not direction(rank, recipient, row["AGGRESSION_from_SubordinateorDominant"]):
                assert n == 0
                discarded += 1
                continue
        key = flock, month, away, session, rank, recipient
        assert key not in valid
        valid[key] = n
    expected = {
        (g, m, a, p, i, j)
        for g, m in BLOCKS
        for a in (1, 3)
        if a == 1 or (g, m) in MATCH
        for p in PHASES
        for i in range(1, 6)
        if i != a
        for j in (range(1, 6) if network else [0])
        if j not in (a, i)
    }
    assert set(valid) == expected
    return valid, {
        "rows": len(rows),
        "structural_zero": discarded,
        "used": len(valid),
        "totals": [groups["A"], groups["B"]],
    }


def read():
    tables = {}
    for file in SOURCE.glob("*.csv"):
        sha = hashlib.sha256(file.read_bytes()).hexdigest()
        (key,) = [name for name, h in TABLES.items() if sha == h]
        with file.open() as f:
            tables[key] = list(csv.DictReader(f))
    assert tables.keys() == TABLES.keys()
    ranks = {(r["GROUP"], r["ID"]): int(r["RANK"]) for r in tables["calls"]}
    assert len(ranks) == 10 and sorted(ranks.values()) == sorted(list(range(1, 6)) * 2)
    evidence = {}
    audit = {}
    for name in TABLES:
        z, r = clean(tables[name], ranks, name != "calls")
        r["published"] = PUBLISHED[name]
        r["agreement"] = r["totals"] == PUBLISHED[name]
        evidence[name] = z
        audit[name] = r
    assert audit["calls"]["agreement"] and audit["preening"]["agreement"]
    return evidence, audit


def timeline(z, key, away, network=False):
    return [
        [
            sum(z[(*key, away, p, i, j)] for j in RANKS if j != i)
            if network
            else z[(*key, away, p, i, 0)]
            for i in RANKS
        ]
        for p in PHASES
    ]


def score(z, ranks=RANKS, stat="increase", log=False):
    a, b, c = [sum(n for i, n in zip(RANKS, row) if i in ranks) for row in z]
    if log:
        a, b, c = map(log1p, (a, b, c))
    return {
        "increase": b - a,
        "drop": b - c,
        "baseline": a,
        "return": c,
        "raw": b,
        "net": b - (a + c) / 2,
    }[stat]


def reference(values, labels):
    assert len(values) == len(labels)
    keys = sorted(set(labels))

    def wins(changes):
        return sum(1 if z > 1e-10 else 0 if z < -1e-10 else 0.5 for z in changes)

    obs = wins(values)
    alt = [
        wins([v * sign[keys.index(k)] for v, k in zip(values, labels)])
        for sign in product((-1, 1), repeat=len(keys))
    ]
    ge = sum(x >= obs for x in alt)
    return {
        "correct": obs,
        "n": len(values),
        "ties": sum(abs(v) <= 1e-10 for v in values),
        "patterns": len(alt),
        "at_least": ge,
        "p": ge / len(alt),
    }


def paired(series, ranks=RANKS, stat="increase", log=False):
    def f(v):
        return score(v, ranks, stat, log)

    changes = [f(a) - f(b) for a, b in series]
    return {
        "differences": changes,
        "by_month": reference(changes, MATCH),
        "by_flock": reference(changes, [k[0] for k in MATCH]),
    }


def maximum_change(z):
    delta = [b - a for a, b in zip(*z[:2])]
    return [i for i, n in zip(RANKS, delta) if n == max(delta)]


def study(z, network=False):
    series = [(timeline(z, k, 1, network), timeline(z, k, 3, network)) for k in MATCH]
    measures = {
        "primary": paired(series),
        "second": paired(series, (2,)),
        "lower": paired(series, (4, 5)),
        "fourth": paired(series, (4,)),
        "fifth": paired(series, (5,)),
        "log": paired(series, log=True),
    }
    for method in ("drop", "baseline", "raw", "return", "net"):
        measures[method] = paired(series, stat=method)
    return {
        "scores": measures,
        "unpaired": [sum(s) for s in timeline(z, ("A", "NOVEMBER"), 1, network)],
        "sessions": [
            {
                "group": g,
                "month": m,
                "absent_first": list(map(sum, a)),
                "absent_third": list(map(sum, b)),
                "highest_increase": [maximum_change(s) for s in (a, b)],
            }
            for (g, m), (a, b) in zip(MATCH, series)
        ],
    }


def analyse():
    d, audit = read()
    return {"audit": audit, **{name: study(z, name != "calls") for name, z in d.items()}}
