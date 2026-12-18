"""Audit binary food sharing against independently joined visit-level behavior."""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0447-distress-at-home")]
import nest_visit as nv  # isort: skip
from collections import Counter
from itertools import product

import numpy as np

LABELS = ("experimental", "natural", "male_first")
MEASURES = (
    "beg_ratio",
    "beg_seconds",
    "beg_count",
    "beg_rate",
    "any",
    "capped",
    "time",
    "chatter",
    "contact",
    "male_chatter",
    "male_contact",
    "male_food",
    "after",
    "male_first",
)


def link():
    rows, _ = nv.read()

    def key(r):
        return (r["BOX"], r["DATA_TYPE"], r["TREATMENT"])

    c = nv.table("Calls")
    v = nv.table("LPFP")
    w = nv.table("Whole_video")
    vis = {key(r): r for r in v.values()}
    assert len(vis) == len(v)
    grouped = {}
    audit = Counter()
    at = {}
    boxes = {}
    for k in c:
        x = v[k]["PAIR"]
        box = c[k]["BOX"].split("_")[0]
        assert boxes.setdefault(x, box) == box
    for r in c.values():
        q = vis[key(r)]
        assert q["BOX_TREATMENT"] == r["BOX_TREATMENT"]
        long = w[q["BOX_TREATMENT"]]
        fed = int(q["FS"])
        assert q["PAIR"] == long["PAIR_ID"]
        assert fed <= int(long["M_FS"])
        if int(long["M_IN"]) == 1:
            assert fed == int(long["M_FS"])
            audit["single_visit_checks"] += 1
        t = float(q["TIME_TOG"])
        assert float(r["TIME_TOG"]) == t
        d = float(r["BEG_F"])
        n = int(r["BEG_COUNT_F"])
        assert abs(100 * n / t - float(r["BEG_COUNT_F_ST"])) < 1e-5
        if d > 0 and n == 0:
            audit["beg_no_count"] += 1
        if d == 0 and n > 0:
            audit["count_no_duration"] += 1
        tag = r["MALE_RETURN_FIRST"] == "Y"
        label = LABELS[2] if tag else LABELS[int(r["DATA_TYPE"] == "NATURAL")]
        after = int(q["TREATMENT"] == "A")
        assert (float(q["TOGETHER_LATENCY_POST_PLAYBACK"]) > 0) == bool(after)
        z = {
            "food": fed,
            "after": after,
            "male_first": int(tag),
            "time": t,
            "beg_seconds": d,
            "beg_count": n,
            "beg_ratio": d / t,
            "beg_rate": n / t,
            "any": int(d > 0),
            "capped": min(d / t, 1),
            "chatter": float(r["CHATTER_F"]) / t,
            "contact": float(r["CONTACT_F"]) / t,
            "male_chatter": float(r["CHATTER_M"]) / t,
            "male_contact": float(r["CONTACT_M"]) / t,
            "male_food": float(r["FOOD_M"]) / t,
            "date_mismatch": int(q["DATE"] != long["DATE"]),
            "duration_mismatch": int(d > t),
            "count_mismatch": int(bool(n) != bool(d)),
        }
        group = grouped.setdefault((label, q["PAIR"]), {})
        assert after not in group
        group[after] = z
        at[r["BOX_TREATMENT"]] = (label, q["PAIR"], after)
    assert len(grouped) == 30
    allrows = []
    for lab, name in zip(LABELS, ("train", "natural", "first"), strict=True):
        for a, b in rows[name]:
            k = at[a["BOX_TREATMENT"]]
            j = at[b["BOX_TREATMENT"]]
            assert k[:2] == j[:2] and k[2] == 0 and j[2] == 1 and k[0] == lab
            z = grouped[k[:2]]
            assert (z[0]["food"], z[1]["food"]) == (a["shared"], b["shared"])
            allrows.append((lab, z[0], z[1]))
    assert len(allrows) == 30
    audit["distinct_boxes"] = len({r["BOX"].split("_")[0] for r in c.values()})
    changed = [x for (_, x), group in grouped.items() if group[0]["food"] != group[1]["food"]]
    for name, names in [("total", list(boxes)), ("changed", changed)]:
        marks = [m for x in names for m in re.findall(r"J[0-9]+", x)]
        assert len(marks) == len(set(marks))
        audit[name + "_unique_marks"] = len(marks)
        audit[name + "_unique_boxes"] = len({boxes[x] for x in names})
    assert audit["changed_unique_boxes"] == len(changed)
    audit["visits"] = len(c)
    audit["food_visits"] = sum(r["food"] for _, a, b in allrows for r in (a, b))
    return allrows, dict(audit)


def pairs(rows):
    for label, a, b in rows:
        if a["food"] == b["food"]:
            continue
        yield (label, a, b) if a["food"] else (label, b, a)


def sign(d):
    return np.where(d > 1.0e-9, 1, np.where(d < -1.0e-9, -1, 0))


def score(d):
    if not len(d):
        return {"n": 0}
    u = sign(np.asarray(d))
    return {
        "n": len(u),
        "wins": int((u == 1).sum()),
        "ties": int((u == 0).sum()),
        "rank": float(0.5 + u.mean() * 0.5),
    }


def within(rows):
    return {k: score([a[k] - b[k] for _, a, b in pairs(rows)]) for k in MEASURES}


def reference(rows):
    tests = list(pairs(rows))
    s = np.array(list(product([1, -1], repeat=len(tests))), dtype=np.int8)
    ok = np.ones(len(s), bool)
    for label in LABELS:
        seq = np.array([int(g == label) * (2 * a["after"] - 1) for g, a, b in tests], dtype=np.int8)
        ok &= s @ seq == seq.sum()
    assert ok[0]
    d = np.array([[a[k] - b[k] for k in MEASURES] for _, a, b in tests])
    values = s @ sign(d).astype(np.int8)

    def tab(v):
        ge = (v >= v[0]).sum(0)
        return {"orders": len(v), "as_high": dict(zip(MEASURES, ge.tolist(), strict=True))}

    return {"all": tab(values), "same_food_order": tab(values[ok])}


def confusion(y, p):
    y = np.asarray(y, bool)
    p = np.asarray(p, bool)
    hits = y & p
    miss = ~p & y
    false = p & ~y
    return {
        "tp": int(hits.sum()),
        "fp": int(false.sum()),
        "tn": int((~p & ~y).sum()),
        "fn": int(miss.sum()),
        "accuracy": float((y == p).mean()),
        "balanced": float((p[y].mean() + (~p[~y]).mean()) / 2),
    }


def learn(x, y, free=False):
    # For the begging measures larger values favor delivery. Let nuisance measures use either sign.
    best = None
    for direction in [1, -1] if free else [1]:
        vals = x * direction
        cuts = np.r_[np.unique(vals), np.inf]
        pred = vals[:, None] >= cuts
        metric = pred[y].sum(0) * (~y).sum() - (pred[~y].sum(0) * y.sum())
        loc = int(np.argmax(metric))
        test = int(metric[loc]), direction, cuts[loc]
        if best is None or test[0] > best[0]:
            best = test
    return best[1:]


def single(rows):
    lab = np.repeat([r[0] for r in rows], 2)
    item = np.repeat(np.arange(len(rows)), 2)
    y = np.array([q["food"] for g, a, b in rows for q in (a, b)], bool)
    out = {}
    for key in MEASURES:
        x = np.array([v[key] for _, a, b in rows for v in (a, b)])
        z = {}
        if key == "any":
            z["fixed"] = confusion(y, x)
            z["by_group"] = {
                g: confusion(y[lab == g], x[lab == g])
                for g in LABELS
                if len(np.unique(y[lab == g])) == 2
            }
        for name, block in (("pair", item), ("group", lab)):
            p = np.zeros(len(y), bool)
            for g in np.unique(block):
                mask = block == g
                direction, t = learn(x[~mask], y[~mask], free=key in ("time", "after", "male_first"))
                p[mask] = x[mask] * direction >= t
            z[name] = confusion(y, p)
        out[key] = z
    return out


def across(rows):
    out = {}
    for k in MEASURES:
        stats = []
        for label in LABELS:
            for j in (1, 2):
                group = [r[j] for r in rows if r[0] == label]
                d = [a[k] - b[k] for a in group for b in group if a["food"] and not b["food"]]
                if d:
                    stats.append({"group": label, "after": j == 2, **score(d)})
        out[k] = {"blocks": stats, "mean": float(np.mean([r["rank"] for r in stats]))}
    return out


def add_one(rows):
    tests = list(pairs(rows))
    d = np.array([[a["beg_count"], b["beg_count"]] for _, a, b in tests])
    t = np.array([[a["time"], b["time"]] for _, a, b in tests])
    return {
        f"{s}_{k}": score((d[:, 0] + s) / t[:, 0] - (d[:, 1] + k) / t[:, 1])
        for s, k in ((0, 0), (1, 0), (0, 1))
    }


def main(rows):
    variants = {
        "all": rows,
        **{g: [r for r in rows if r[0] == g] for g in LABELS},
        "usual": [r for r in rows if r[0] != LABELS[-1]],
    }
    for flag, columns in [
        ("duration", ["duration_mismatch"]),
        ("date", ["date_mismatch"]),
        ("both", ["duration_mismatch", "date_mismatch"]),
        ("strict", ["duration_mismatch", "date_mismatch", "count_mismatch"]),
    ]:
        variants["omit_" + flag] = [r for r in rows if not any(v[k] for v in r[1:] for k in columns)]
    for j, lab in [(1, "before"), (2, "after")]:
        variants["food_" + lab] = [r for r in rows if r[j]["food"]]
    return {
        "comparisons": {k: within(v) for k, v in variants.items()},
        "reference": {k: reference(variants[k]) for k in ("all", "usual", "omit_both", "omit_strict")},
        "single_visit": {k: single(variants[k]) for k in ("all", "omit_strict")},
        "same_period": across(rows),
        "sensitivity": add_one(rows),
        "raw": [{"group": g, "before": a, "after": b} for g, a, b in rows],
    }
