"""Learn cross-call feature associations in passive trials, test on different recordings."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0403-which-call-draws-a-reply")]
import stimulus as st  # isort: skip

import numpy as np


def available(d, other):
    """First response, no intervening call, clear on both sides under the measured segmentation."""
    h = d["heard"]
    idx = d["recipient"]
    end = other["end"]
    t = other["t"]
    g = other["segment"]
    use = d["answer"] & (idx == h + 1) & (idx < len(t) - 1)
    after = np.clip(idx + 1, 0, len(t) - 1)
    wait = end[idx] - t[idx]
    use &= (wait >= 50_000) & (wait <= 250_000) & (t[idx] - st.previous_end(other)[idx] >= 50_000)
    use &= (g[after] == g[idx]) & (t[after] - end[idx] >= 50_000)
    ix = np.flatnonzero(use)
    v = {k: z[ix] for k, z in d.items()}
    v["reply"] = other["features"][idx[ix]]
    v["reply_length"] = wait[ix]
    v["a"] = st.rank(v["features"])
    v["b"] = st.rank(v["reply"])
    return v


def pairs(v):
    """All comparisons without ever using another block or a different listener."""
    i, j = [], []
    g = st.blocks(v)
    for label in np.unique(g):
        rows = np.flatnonzero(g == label)
        a, b = np.triu_indices(len(rows), 1)
        i.extend(rows[a])
        j.extend(rows[b])
    i = np.asarray(i, int)
    j = np.asarray(j, int)
    assert np.all(v["time"][j] >= v["time"][i])
    ok = (v["time"][j] - v["time"][i]) >= 3_000_000
    return i[ok], j[ok]


def association(v):
    i, j = pairs(v)
    if not len(i):
        return None
    x = v["a"][i] - v["a"][j]
    y = v["b"][i] - v["b"][j]
    return x.T @ y / len(i)


def compare(v, w, guard=None):
    i, j = pairs(v)
    if guard == "brief":
        keep = v["time"][j] - v["time"][i] <= 60_000_000
    elif guard == "lag":
        keep = abs(v["lag"][j] - v["lag"][i]) <= 100_000
    elif guard == "length":
        keep = abs(v["length"][j] - v["length"][i]) <= 20_000
    elif guard == "later":
        valid = np.r_[np.diff(v["day"]) == 0, False]
        keep = valid[i] & valid[j]
    else:
        keep = np.ones(len(i), bool)
    i, j = i[keep], j[keep]
    out = {"n": len(i), "events": len(np.unique(np.r_[i, j]))}
    if not len(i):
        return out
    a = v["a"][i] - v["a"][j]
    off = int(guard == "later")
    b = v["b"][i + off] - v["b"][j + off]
    if guard == "duration":
        comparison = np.sign(v["length"][i] - v["length"][j]) * np.sign(
            v["reply_length"][i] - v["reply_length"][j]
        )
    else:
        comparison = np.einsum("ij,ij->i", a @ w, b)
    wins = int((comparison > 1e-12).sum())
    tie = int((np.abs(comparison) <= 1e-12).sum())
    out.update(
        wins=wins, ties=tie, score=(wins + tie / 2) / len(i), gain=(wins + tie / 2) / len(i) - 0.5
    )
    return out


def calculate(train, test, labels):
    paths = st.b.audit.sd.files()
    scores = {}
    weights = {}
    events = {"train": {}, "test": {}}
    for k, s in train.items():
        v = available(s.data, st.load(paths[k]))
        weights[k] = association(v)
        events["train"][k] = len(v["day"])
    center, n = st.combine(train, weights, set())
    order = np.argsort(-np.abs(center.ravel()))[:8]
    effects = [
        (st.KEYS[i], st.KEYS[j], float(center[i, j]))
        for i, j in zip(*np.unravel_index(order, center.shape), strict=True)
    ]
    for k, s in test.items():
        v = available(s.data, st.load(paths[k]))
        w, _ = st.combine(train, weights, s.exclude)
        events["test"][k] = len(v["day"])
        for check in ("primary", "duration", "brief", "lag", "length", "later"):
            scores.setdefault(check, {})[k] = compare(v, w, check)
    out = {"events": events, "weights": effects, "subjects": n}
    for key, t in scores.items():
        z = st.rep.together({k: v for k, v in t.items() if "gain" in v}, labels)
        z.update(
            sessions=t,
            comparisons=sum(v["n"] for v in t.values()),
            involved=sum(v["events"] for v in t.values()),
            wins=sum(v.get("wins", 0) for v in t.values()),
            ties=sum(v.get("ties", 0) for v in t.values()),
        )
        out[key] = z
    q = out["primary"]["source"]
    out["passes"] = bool(
        q["n"] >= 6 and q["mean"] >= 0.05 and q["p"] <= 0.05 and q["positive"] > q["n"] / 2
    )
    return out
