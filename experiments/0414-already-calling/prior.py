"""Isolated playback slots and activity before the slot."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0407-the-second-call")]
import doublet as d  # isort: skip

import json

import numpy as np

S = 1_000_000
ORDER = ("quiet_empty", "quiet_sound", "recent_empty", "recent_sound")
WINDOWS = {
    "primary": (100, 800.001),
    "before": (-1600, -899.999),
    "earlier": (-2900, -2199.999),
    "late": (800.001, 2000.001),
    "net": (100, 2000.001),
    "early": (100, 300),
    "middle": (300, 500),
    "last": (500, 800.001),
    "after250": (250, 800.001),
}


def occupied(x, step, guard=2):
    span = int(guard / step)
    i = np.arange(span, len(x["time"]) - span)
    a, b = i - span, i + span
    keep = (x["piece"][a] == x["piece"][b]) & (x["segment"][a] == x["segment"][b])
    keep &= x["time"][a] // (90 * S) == x["time"][b] // (90 * S)
    unanimous = np.ones(len(i), bool)
    confirmed = np.ones(len(i), bool)
    for j in range(-span, span + 1):
        u = i + j
        keep &= x["score"][u] & (x["support"][u] > 0)
        sound = x["pred"][u]
        if j:
            keep &= ~sound
        unanimous &= (x["support"][u] >= 2) & ((x["votes"][u] == 0) | (x["votes"][u] == x["support"][u]))
        confirmed &= (x["detections"][u] == sound.astype(int)) & ((x["error"][u] <= 0.08) == sound)
    j = i[keep]
    return {
        "when": x["time"][j],
        "segment": x["segment"][j],
        "sound": x["pred"][j],
        "unanimous": unanimous[keep],
        "confirmed": confirmed[keep],
    }


def age(t, q):
    i = np.searchsorted(t, q)
    return q - np.r_[-(10**15), t][i]


def events(slots, t, g, listener, days, windows=WINDOWS, guard=2, extra=None):
    out = []
    for k in np.unique(slots["segment"]):
        m = g == k
        if not m.any():
            raise ValueError(f"No observation segment {k}")
        q = slots["when"]
        mask = (slots["segment"] == k) & (q >= t[m].min() + guard * S) & (q <= t[m].max() - guard * S)
        if not mask.any():
            continue
        assert len(np.unique(days[m])) == 1
        y = t[m & listener]
        assert np.all(np.diff(y) >= 0)
        v = {name: a[mask] for name, a in slots.items()}
        q = v["when"]
        assert q.min() + min(round(a * 1000) for a, b in windows.values()) >= t[m].min()
        assert q.max() + max(round(b * 1000) - 1 for a, b in windows.values()) <= t[m].max()
        v["age"] = age(y, q)
        v["day"] = np.full(len(q), days[m][0])
        for name, (a, b) in windows.items():
            v[name] = d.count(y, q, round(a * 1000), round(b * 1000))
        if extra is not None:
            extra(v, y)
        out.append(v)
    result = {name: np.concatenate([v[name] for v in out]) for name in out[0]}
    ix = np.lexsort((result["when"], result["day"]))
    assert np.all(np.diff(result["when"][ix])[np.diff(result["day"][ix]) == 0] > 350_000)
    return {name: a[ix] for name, a in result.items()}


def read(**kwargs):
    results = json.loads((d.pm.HERE / "results.json").read_text())["sessions"]
    design, ids, paths, _ = d.pm.sd.load()
    data = {}
    for sid, info in results.items():
        if not info["pass"]:
            continue
        k = int(sid)
        x = occupied(d.pm.load(k), d.pm.period(k), kwargs.get("guard", 2))
        with np.load(paths[k], allow_pickle=False) as a:
            v = events(x, a["t"], a["segment"], a["side"] == ids[k], a["day"], **kwargs)
        data[k] = (v, design[k][1][0])
    assert len(data) == 13
    return data


def compare(block, group, y, groups=4):
    length = (int(block.max()) + 1) * groups if len(group) else 0
    code = block * groups + group
    n = np.bincount(code, minlength=length).reshape(-1, groups)
    ok = (n > 0).all(1)
    if not ok.any():
        return None
    weights = 1 / (1 / n[ok]).sum(axis=1)
    sums = np.bincount(code, weights=y, minlength=length).reshape(-1, groups)
    return {
        "blocks": int(ok.sum()),
        "n": n[ok].sum(0).tolist(),
        "outcome": np.average(sums[ok] / n[ok], weights=weights, axis=0).tolist(),
    }


def classify(age, min_age=100_000):
    recent = (age >= min_age) & (age <= 800_000)
    quiet = age > 2_000_000
    return recent, quiet


def score(v, variant="primary"):
    recent, quiet = classify(v["age"], 200000 if variant == "age200" else 100000)
    keep = recent | quiet
    code = 2 * recent.astype(int) + v["sound"].astype(int)
    y = v.get(variant, v["primary"]) if variant in WINDOWS else v["primary"]
    if variant == "any":
        y = y > 0
    if variant in ("unanimous", "confirmed"):
        keep &= v[variant]
    if variant in ("first", "second"):
        early = np.arange(len(keep)) < len(keep) // 2
        keep &= early if variant == "first" else ~early
    if variant == "past_age_ms":
        y = np.where(recent, v["age"] / 1e3, 0)
    block = np.unique(np.column_stack([v["day"], v["when"] // (1800 * S)]), return_inverse=True, axis=0)[
        1
    ]
    return compare(block[keep], code[keep], y[keep])


def aggregate(data, variant="primary", period=None):
    table = {
        k: r
        for k, (v, _) in data.items()
        if (period is None or d.pm.period(k) == period) and (r := score(v, variant)) is not None
    }
    birds = sorted({data[k][1] for k in table})
    if not birds:
        return {"subjects": 0}
    a = np.array(
        [
            np.mean([r["outcome"] for k, r in table.items() if data[k][1] == bird], axis=0)
            for bird in birds
        ]
    )
    quiet = a[:, 1] - a[:, 0]
    recent = a[:, 3] - a[:, 2]
    contrast = recent - quiet
    sign = d.ps.signs(contrast)
    p = min(1.0, 2 * min(sign["p"], d.ps.signs(-contrast)["p"]))
    out = {
        "subjects": len(birds),
        "sessions": len(table),
        "outcome": a.mean(0).tolist(),
        "n": np.sum([v["n"] for v in table.values()], axis=0).tolist(),
        "quiet": float(quiet.mean()),
        "recent": float(recent.mean()),
        "difference": float(contrast.mean()),
        "positive": sign["positive"],
        "omit_range": sign["omit_range"],
        "p": p,
        "values": contrast.tolist(),
    }
    if variant == "primary":
        out["table"] = table
        out["quiet_test"] = d.ps.signs(quiet)
        out["recent_test"] = d.ps.signs(recent)
    return out


def evaluate(data):
    variants = [*WINDOWS, "any", "age200", "unanimous", "confirmed", "first", "second", "past_age_ms"]
    out = {k: aggregate(data, k) for k in variants}
    for step in (0.5, 1.0):
        out[f"grid_{step}"] = aggregate(data, period=step)
    v = out["primary"]
    out["passes"] = (
        v["subjects"] >= 8
        and abs(v["difference"]) >= 0.03
        and v["p"] <= 0.05
        and abs(out["before"]["difference"]) < abs(v["difference"])
    )
    return out
