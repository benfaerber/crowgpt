"""Rebuild the small crow and raven comparisons and one rook passage for local listening."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / k)
    for k in (
        "0437-three-crows",
        "0439-raven-audience",
        "0434-two-nesting-females",
        "0359-social-notebook",
    )
]

import absent_rank as ar  # isort: skip
import audience as au  # isort: skip
import two_at_nest as tn  # isort: skip
import rook_examples as clips  # isort: skip

import json
from itertools import combinations, product

import numpy as np


def result(folder, key="results"):
    return json.loads((HERE.parent / folder / (key + ".json")).read_text())


def absent():
    calls = ar.read()[0]["calls"]
    audit = result("0437-three-crows", "audit")
    out = []
    for row in audit["common"]:
        k = (row["flock"], row["month"])
        z = ar.timeline(calls, k, row["away"])
        assert [sum(v) for v in z] == row["counts"]
        out.append({"flock": k[0], "month": k[1].title(), "away": row["away"], "counts": z})
    for n in (1, 2, 3):
        for cols in combinations(range(3), n):
            right = sum(
                (ar.score(r["counts"], [ar.RANKS[k] for k in cols]) > 0) == (r["away"] == 1) for r in out
            )
            assert right == audit["subsets"]["".join(str(ar.RANKS[k]) for k in cols)]["right"]
    return out


def rivals():
    rows = au.calls(next(au.SOURCE.glob("*.xlsx")))
    expected = result("0439-raven-audience")
    assert expected["transfer"] == au.holdout(rows)
    a, b, *_ = au.split(rows)
    keys = sorted({x.dyad for x in a} & {x.dyad for x in b})
    groups = au.components(keys)
    pairs = []
    for names in keys:
        x, y = [[r.rate for r in records if r.dyad == names] for records in (a, b)]
        component = next(i for i, c in enumerate(groups) if names[0] in c)
        pairs.append({"a": x, "b": y, "set": component})
    comparisons = [x / y for pair in pairs for x, y in product(pair["a"], pair["b"])]
    check = result("0441-what-a-rate-hides")
    for r in check["same_opponents"]["table"]:
        assert sum(x > r["factor"] for x in comparisons) == r["necessarily_more"]
    assert len(comparisons) == 8
    return sorted(pairs, key=lambda r: min(r["a"]) / max(r["b"]))


def exchange(files):
    stem, seq, names = tn.target()
    chosen = [m for m in seq if tn.FOCUS[0] * tn.SEC <= m.start < tn.FOCUS[1] * tn.SEC]
    actual = [names.index(m.name) for m in chosen]
    d = result("0434-two-nesting-females", "diagnostics")
    rates = result("0434-two-nesting-females")
    assert len(chosen) == 18 and d["labels"] == actual
    ref = [m.name for m in chosen]
    x = clips.Example(stem, [m.row for m in chosen], ref, ref, "passage", 1)
    row, _ = clips.render(x, files[2022][stem])
    m = {k: row[k] for k in ["segments", "audio", "image", "length"]}
    m.update(names=list(names), labels=actual, cluster=d["clusters"]["voice"]["predicted"])
    for key in ("winter", "nest"):
        record = rates[key]["voice"]["focus"]
        assert record["labels"] == actual
        scores = record["log_odds"]
        assert [int(x > 0) for x in scores] == record["predicted"]
        comparisons = [
            int(scores[i] > scores[j])
            for i, j in product(range(18), repeat=2)
            if actual[i] and not actual[j]
        ]
        assert np.isclose(np.mean(comparisons), record["joint"])
        m[key] = scores
    return m
