"""Band-limited exposure contrasts from separately recovered slots."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0406-shared-schedules")]
import presentation as pm  # isort: skip

import json

import numpy as np
import pairsets as ps

ORDER = ("neither", "late", "early", "both")
COEFFICIENT = np.array([1.0, -1.0, -1.0, 1.0])


def exposure(d, step, distance=1):
    """Two slots with no other assigned playback nearby."""
    if not isinstance(distance, int) or distance < 1:
        raise ValueError(distance)
    n = len(d["time"])
    past = int(2 / step)
    future = int(0.8 / step)
    a = np.arange(past, n - distance - future)
    left = a - past
    right = a + distance + future
    keep = d["piece"][left] == d["piece"][right]
    keep &= d["time"][left] // 90_000_000 == d["time"][right] // 90_000_000
    # Require coverage in the same held-out portion for all slots of the history.
    unanimous = np.ones(len(a), bool)
    confirmed = np.ones(len(a), bool)
    for j in range(-past, distance + 1 + future):
        ii = a + j
        keep &= d["score"][ii] & (d["support"][ii] > 0)
        sound = d["pred"][ii]
        if j not in (0, distance):
            keep &= ~sound
        unanimous &= (d["support"][ii] >= 2) & (
            (d["votes"][ii] == 0) | (d["votes"][ii] == d["support"][ii])
        )
        confirmed &= (d["detections"][ii] == sound.astype(int)) & ((d["error"][ii] <= 0.08) == sound)
    i = a[keep]
    return {
        "a": d["time"][i],
        "b": d["time"][i + distance],
        "segment": d["segment"][i],
        "group": 2 * d["pred"][i].astype(int) + d["pred"][i + distance].astype(int),
        "unanimous": unanimous[keep],
        "confirmed": confirmed[keep],
    }


def count(t, starts, lower, upper):
    # Half-open bounds, microseconds.
    return np.searchsorted(t, starts + upper) - np.searchsorted(t, starts + lower)


def responses(slots, t, segment, bird, day, augment=None):
    """No exclusion based on the listener's answer to either slot."""
    rows = []
    for g in np.unique(slots["segment"]):
        f = segment == g
        y = t[f & bird]
        use = (
            (slots["segment"] == g)
            & (slots["a"] >= t[f].min() + 2_000_000)
            & (slots["b"] <= t[f].max() - 800_000)
        )
        if not use.any():
            continue
        d = {k: v[use] for k, v in slots.items()}
        a, b = d["a"], d["b"]
        assert len(np.unique(day[f])) == 1
        d["day"] = np.full(len(a), day[f][0])
        d["quiet"] = count(y, a, -2_000_000, 0) == 0
        d["primary"] = count(y, b, 100_000, 800_001)
        d["before_a"] = count(y, a, -900_000, -200_000)
        d["before_b"] = count(y, b, -400_000, 0)
        d["from250"] = count(y, b, 250_000, 800_001)
        for start, end in [(100, 300), (300, 500), (500, 800)]:
            d["bin" + str(start)] = count(y, b, 1000 * start, 1000 * end + (end == 800))
        if augment is not None:
            augment(d, y)
        rows.append(d)
    if not rows:
        return {}
    z = {k: np.concatenate([d[k] for d in rows]) for k in rows[0]}
    order = np.lexsort((z["a"], z["day"]))
    assert np.all(np.diff(z["a"][order])[np.diff(z["day"][order]) == 0] > 350_000)
    return {k: v[order] for k, v in z.items()}


def read():
    results = json.loads((pm.HERE / "results.json").read_text())["sessions"]
    design, listener, paths, _ = pm.sd.load()
    data = {}
    for sid, z in results.items():
        k = int(sid)
        slots = exposure(pm.load(k), pm.period(k))
        with np.load(paths[k], allow_pickle=False) as f:
            d = responses(slots, f["t"], f["segment"], f["side"] == listener[k], f["day"])
        if d:
            data[k] = (d, design[k][1][0], z["pass"])
    return data


def scores(d, variant="primary"):
    y = (
        d[variant]
        if variant in {"before_a", "before_b", "bin100", "bin300", "bin500", "from250"}
        else d["primary"]
    )
    if variant != "count":
        y = y > 0
    keep = d[variant] if variant in {"unanimous", "confirmed", "quiet"} else np.ones(len(y), bool)
    if variant in ("first", "last"):
        first = np.arange(len(y)) < len(y) // 2
        keep &= first if variant == "first" else ~first
    block = np.unique(
        np.stack([d["day"], d["b"] // 1_800_000_000], axis=1), axis=0, return_inverse=True
    )[1]
    code = block[keep] * 4 + d["group"][keep]
    length = (int(block.max()) + 1) * 4
    n = np.bincount(code, minlength=length).reshape(-1, 4)
    sums = np.bincount(code, weights=y[keep], minlength=length).reshape(-1, 4)
    ok = (n > 0).all(1)
    if not ok.any():
        return None
    w = 1 / (1 / n[ok]).sum(1)
    means = sums[ok] / n[ok]
    by = np.average(means, axis=0, weights=w)
    score = float(by @ COEFFICIENT)
    # Correct for independent chances to elicit a reply above a common baseline.
    independent = (
        float(1 - (1 - by[1]) * (1 - by[2]) / (1 - by[0])) if by[0] < 1 and variant != "count" else None
    )
    return {
        "total": int(keep.sum()),
        "blocks": int(ok.sum()),
        "n": n[ok].sum(0).tolist(),
        "positive": int(np.sum(means @ COEFFICIENT > 1.0e-12)),
        "prob": by.tolist(),
        "difference": score,
        "extra": float(by[3] - independent) if independent is not None else None,
    }


def calculate(subset, variant):
    table = {k: v for k, (d, _, _) in subset.items() if (v := scores(d, variant)) is not None}
    birds = sorted({subset[k][1] for k in table})
    if not birds:
        return {"subjects": 0}

    def group(q):
        return np.array(
            [np.mean([q(v) for k, v in table.items() if subset[k][1] == s], axis=0) for s in birds]
        )

    prob = group(lambda v: v["prob"])
    x = prob @ COEFFICIENT
    upper = ps.signs(x)
    p = min(1.0, 2 * min(upper["p"], ps.signs(-x)["p"]))
    result = {
        "subjects": len(birds),
        "sessions": len(table),
        "prob": prob.mean(0).tolist(),
        "n": np.sum([v["n"] for v in table.values()], axis=0).tolist(),
        "blocks": sum(v["blocks"] for v in table.values()),
        "total": sum(v["total"] for v in table.values()),
        "positive": int(upper["positive"]),
        "negative": int((x < -1e-12).sum()),
        "mean": float(x.mean()),
        "p": p,
        "differences": x.tolist(),
        "omit_range": upper["omit_range"],
        "b_only": ps.signs(prob[:, 1] - prob[:, 0]),
        "b_after_a": ps.signs(prob[:, 3] - prob[:, 2]),
    }
    if all(v["extra"] is not None for v in table.values()):
        result["above_independence"] = float(group(lambda v: v["extra"]).mean())
    if variant == "primary":
        result["by_session"] = table
    return result


def evaluate(data, step, all_sessions=False):
    subset = {k: v for k, v in data.items() if pm.period(k) == step and (v[2] or all_sessions)}
    out = {}
    for v in (
        "primary",
        "before_a",
        "before_b",
        "count",
        "from250",
        "bin100",
        "bin300",
        "bin500",
        "quiet",
        "unanimous",
        "confirmed",
        "first",
        "last",
    ):
        out[v] = calculate(subset, v)
    return out


def passed(results):
    v = results["primary"]
    return bool(
        v["subjects"] >= 7
        and abs(v["mean"]) >= 0.02
        and v["p"] <= 0.05
        and v["positive" if v["mean"] > 0 else "negative"] * 2 > v["subjects"]
        and v["b_only"]["mean"] > 0
        and abs(results["before_a"]["mean"]) < abs(v["mean"])
    )
