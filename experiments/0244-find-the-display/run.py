"""Read the frozen, silent, sound-selected comparisons from 0244."""

import csv
import hashlib
import json
from collections import Counter

import numpy as np
from blind import HERE, OUT, digest, order
from detail import DETAIL
from scipy.stats import binomtest

DECK = "3393bf8a94cc6277301e0e97c5f22bbe1fff4f1e4560bf6541af54436930ff08"
READ = "cf35ce6d9a4e0fc485b6773dc7a474b7b89fec586875a3a82003da9713510995"


def reveal():
    v = json.loads((OUT / "pairs.json").read_text())
    key = order()
    assert digest(key) == DECK
    p = HERE / "marks.tsv"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == READ
    marks = list(csv.DictReader(p.read_text().splitlines(), delimiter="\t"))
    assert len(marks) == len(key)
    for row, mark in zip(key, marks, strict=True):
        assert row["no"] == int(mark["no"])
        assert row["no"] in DETAIL or mark["raw"] == mark["final"]
        for k in ["raw", "final"]:
            x = mark[k]
            assert x[0] in "DPHCX" and not set(x[1:]) - set("BGWT")
        v["pairs"][row["id"]][row["side"]].update(mark)
    return v


def count(a, b, test=False):
    yes = int((a & ~b).sum())
    no = int((b & ~a).sum())
    r = {
        "target": int(a.sum()),
        "control": int(b.sum()),
        "both": int((a & b).sum()),
        "target_only": yes,
        "control_only": no,
    }
    if test:
        r["p"] = (
            binomtest(yes, yes + no, alternative="greater").pvalue if yes + no else 1.0
        )
        r["informative"] = bool(yes + no)
    return r


def describe(pairs, name, test=False):
    out = {"n": len(pairs)}
    for key in [name, "any_crow", "level", "size", "small"]:
        a, b = [np.array([v[k][key] for v in pairs]) for k in ["target", "control"]]
        out[key] = {
            "mean_target": float(a.mean()),
            "mean_control": float(b.mean()),
            "median_difference": float(np.median(a - b)),
        }
    for s in ["D", "DP", "B", "G", "W", "T", "H", "X", "C"]:
        a, b = [
            np.array([any(c in v[k]["final"] for c in s) for v in pairs])
            for k in ["target", "control"]
        ]
        out[s] = count(a, b, test and s == "D")
    return out


def main():
    v = reveal()
    pairs = v.pop("pairs")
    m = [q[k] for q in pairs for k in ("target", "control")]
    v.update(
        order_digest=DECK,
        marks_digest=READ,
        detail=len(DETAIL),
        changed=sum(r["raw"] != r["final"] for r in m),
    )
    for k in ("raw", "final"):
        v[k] = dict(Counter(r[k][0] for r in m))
    for name in ("reviewed", "gesture"):
        g = [q for q in pairs if q["axis"] == name]
        assert len(g) == (150 if name == "reviewed" else 80)
        assert all(
            r["target"][name] >= r["control"][name]
            and abs(r["target"]["level"] - r["control"]["level"]) <= 1
            for r in g
        )
        h = [
            r for r in g if all("X" not in r[k]["final"] for k in ("target", "control"))
        ]
        b = [r for r in h if all("B" in r[k]["final"] for k in ("target", "control"))]
        v[name] = {
            "all": describe(g, name, name == "reviewed"),
            "readable": describe(h, name),
            "two_visible": describe(b, name),
        }
        print(name, v[name]["all"])
    v["passes"] = v["reviewed"]["all"]["D"]["p"] < 0.05
    (HERE / "results.json").write_text(json.dumps(v, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
