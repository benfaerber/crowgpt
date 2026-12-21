"""Join the frozen panel read to the 0229 peak positions."""

import csv
import hashlib
import json
import pickle
from collections import Counter, defaultdict

import numpy as np
from cards import HERE, OUT, SOURCE, cases, digest, index, rows

FROZEN = "42f1c3d716e7d803b6ef2e05f574ff771242e7ccec10635df92c74fffdfa3e60"
KEY = "ff16efebd23cf455a258192ebc45e50eec26641ea35a3abe38114ebf5cfa4fd5"


def joined():
    src = {r["id"]: r for r in index()}
    old = {r["id"]: r for r in rows()}
    key = json.loads((OUT / "key.json").read_text())
    assert digest(key) == KEY and key == cases()
    file = HERE / "marks.tsv"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == FROZEN
    z = pickle.loads((SOURCE / "rattle.pkl").read_bytes())
    out = []
    with file.open() as f:
        for v, r in zip(csv.DictReader(f, delimiter="\t"), key, strict=True):
            assert int(v["no"]) == r["no"]
            n = r["id"]
            grade = v["grade"]
            assert grade in "RPXU" and (grade in "RP") == (v["start"] != "-")
            a = r["s"]
            q = src[n] | r | {"mark": grade, "multi": v["multiple"] == "1"}
            if grade in "RP":
                s, e = float(v["start"]), float(v["end"])
                assert 0 <= s < e <= 3
                if r["reverse"]:
                    s, e = 3 - e, 3 - s
                q.update(a=a + s, b=a + e)
            if r["kind"] != "center":
                j = int(np.flatnonzero(z[n]["t"] == a)[0])
                q.update(score=float(z[n]["y"][j]), db=float(z[n]["db"][j]))
            if n in old:
                t = old[n]["train"]
                mid = (t["first"] + t["last"]) * 0.001
                q.update(
                    prior=old[n]["grade"],
                    covers=a <= mid < a + 3,
                    oldmid=mid,
                    disjoint=t["last"] * 0.002 < a or t["first"] * 0.002 >= a + 3,
                )
            out.append(q)
    return out


def tally(g):
    c = Counter(r["mark"] for r in g)
    return {
        "n": len(g),
        "contributors": len({r["who"] for r in g}),
        **{k: c[k] for k in "RPXU"},
        "multiple": sum(r["multi"] for r in g),
        "R_multiple": sum(r["multi"] and r["mark"] == "R" for r in g),
    }


def pairs(g):
    p = {r["id"]: r for r in g if r["kind"] == "peak"}
    return [(p[r["id"]], r) for r in g if r["kind"] == "comparison"]


def effect(g, positive):
    groups = defaultdict(list)
    for a, b in g:
        groups[a["who"]].append((a["mark"] in positive, b["mark"] in positive))
    y = np.stack([np.mean(v, 0) for v in groups.values()])
    d = y[:, 0] - y[:, 1]
    rng = np.random.default_rng(248)
    mean = d.mean()
    bs = d[rng.integers(0, len(d), size=(20000, len(d)))].mean(1)
    # Exclude zeros only from the randomization, keeping them in estimates.
    nonzero = d[d != 0]
    observed = nonzero.sum()
    n = len(nonzero)
    exact = n <= 18
    total = 2**n if exact else 200000
    hits = 0
    for a in range(0, total, 2500):
        b = min(total, a + 2500)
        sign = (
            1 - 2 * ((np.arange(a, b)[:, None] >> np.arange(n)) % 2)
            if exact
            else rng.choice([-1, 1], size=(b - a, n))
        )
        hits += int(np.sum(sign @ nonzero >= observed - 1e-10))
    p = hits / total if exact else (1 + hits) / (total + 1)
    return {
        "files": len(g),
        "contributors": len(d),
        "raw": [sum(a["mark"] in positive for a in h) for h in zip(*g, strict=True)],
        "means": y.mean(0),
        "difference": mean,
        "ci": np.percentile(bs, [2.5, 97.5]),
        "p": p,
        "more": sum(d > 0),
        "less": sum(d < 0),
    }


def output(g):
    p = pairs(g)
    assert all(
        a["score"] >= b["score"] and abs(a["s"] - b["s"]) >= 3 - 1e-6 for a, b in p
    )
    peak = [r for r in g if r["kind"] == "peak"]
    old = [r for r in g if r["kind"] == "old"]
    z = {
        k: tally([r for r in g if r["kind"] == k])
        for k in ["peak", "comparison", "center"]
    }
    for label in "RX":
        h = [r for r in old if r["prior"] == label]
        for name, y in [
            ("all", h),
            ("away", [r for r in h if not r["covers"]]),
            ("disjoint", [r for r in h if r["disjoint"]]),
        ]:
            z[f"old_{label}_{name}"] = tally(y)
    z["direction"] = {
        str(k): tally([r for r in peak if r["reverse"] == k]) for k in [False, True]
    }
    z["check"] = {
        name: {s: effect(rows, s) for s in ["R", "RP"]}
        for name, rows in [
            ("all", p),
            ("unseen", [(a, b) for a, b in p if not a["seen_person"]]),
            ("level", [(a, b) for a, b in p if abs(a["db"] - b["db"]) <= 1]),
        ]
    }
    z["level_abs_db"] = np.percentile(
        [abs(a["db"] - b["db"]) for a, b in p], [25, 50, 75, 95]
    )
    z["old_R_time"] = sum(
        r["mark"] == "R" and r["a"] - 0.05 <= r["oldmid"] <= r["b"] + 0.05
        for r in g
        if r["kind"] == "center"
    )
    return z


def save(file, z):
    def native(v):
        if isinstance(v, np.generic):
            return v.item()
        if isinstance(v, np.ndarray):
            return v.tolist()
        raise TypeError(type(v))

    file.write_text(json.dumps(z, default=native, allow_nan=False, indent=2) + "\n")
