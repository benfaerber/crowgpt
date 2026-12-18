"""Recompute opportunities before observing the recipient's first reply."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0403-which-call-draws-a-reply")]
import stimulus as st  # isort: skip

import numpy as np


def full(d, i):
    g = d["segment"]
    last = np.searchsorted(g, g[i], side="right") - 1
    return (d["t"][last] - d["t"][i] >= 1_200_000) & (d["t"][i] - st.previous_end(d)[i] >= 50_000)


def opportunities(x, y, i, j):
    """x is y only for the fixed and random interval presentations."""
    a = st.rep.responses(x, i)
    r = st.rep.responses(y, j)
    length = x["end"][i] - x["t"][i]
    local = y["end"][j] - y["t"][j]
    use = a["use"] & r["use"] & full(x, i) & full(y, j)
    use &= (length >= 50_000) & (length <= 200_000)
    if x is not y:
        use &= st.guard(x, i)
    same = j.copy()
    rows = np.flatnonzero(y["side"] == y["side"][j[0]])
    pos = np.searchsorted(rows, j)
    assert np.all(rows[pos] == j)
    nxt = pos + 1
    same[nxt < len(rows)] = rows[nxt[nxt < len(rows)]]
    repeat = y["t"][same] - y["t"][j]
    repeat[(same == j) | (y["segment"][same] != y["segment"][j])] = 10**15
    use &= repeat >= 250_000
    return {
        k: v[use]
        for k, v in {
            "time": x["t"][i],
            "day": x["day"][i],
            "length": length,
            "local": local,
            "lag": r["delay"],
            "isolated": repeat > 800_000,
        }.items()
    }


def read():
    b = st.b
    design, listener, _, _ = b.audit.sd.load()
    mapping = b.audit.replay_map()
    train, test, labels = {}, {}, {}
    for k, (kind, people) in design.items():
        if kind in ("random", "fixed"):
            x = b.session(k)
            idx = np.flatnonzero(x["side"] != listener[k])
            train[k] = st.Set(k, people[0], {people[0]}, opportunities(x, x, idx, idx))
        if kind == "yoked":
            s, who, other = mapping[k]
            if people[0] == other:
                continue
            with np.load(b.CACHE / f"index-{k}.npz", allow_pickle=False) as f:
                i, j = f["original"], f["playback"]
            x, y = b.session(s), b.session(k)
            assert np.array_equal(x["day"][i], y["day"][j])
            assert (x["names"][x["side"][i]] == who).all() and (y["side"][j] != listener[k]).all()
            test[k] = st.Set(k, people[0], {people[0], who, other}, opportunities(x, y, i, j))
            labels[k] = s, people[0], False
    assert len(train) == 30 and len(test) == 13
    return train, test, labels


def balanced(table, labels):
    eligible = {k: v for k, v in table.items() if "gain" in v}
    if labels is not None:
        result = st.rep.together(eligible, labels)
    else:
        subjects = sorted({v["who"] for v in eligible.values()})
        scores = [np.mean([v["gain"] for v in eligible.values() if v["who"] == s]) for s in subjects]
        result = {"recipient": st.rep.ps.signs(scores)}
    result["n"] = sum(v["n"] for v in table.values())
    result["by_session"] = {k: {a: b for a, b in v.items() if a != "who"} for k, v in table.items()}
    return result


def good(z, minimum):
    v = z["source"]
    return bool(
        v["n"] >= 6
        and v["mean"] >= minimum
        and v["p"] <= 0.025
        and v["positive"] * 2 > v["n"]
        and z["recipient"]["mean"] > 0
    )


def time_ranges(d):
    lag = d["lag"]
    gap = lag - d["length"]
    full = np.ones(len(lag), bool)
    standard = (lag >= 100_000) & (lag <= 800_000)
    most = (lag >= 250_000) & (lag <= 800_000)
    return {
        "start": (standard, full),
        "wide": ((lag >= 100_000) & (lag <= 1_200_000), full),
        "early": ((lag >= 100_000) & (lag < 250_000), full),
        "late": (most, full),
        "guarded": (most, lag >= 250_000),
        "finish": ((gap >= 50_000) & (gap <= 600_000), full),
        "isolated": (standard, d["isolated"]),
    }


def ranks(cases, labels=None):
    tables = {}
    for k, s in cases.items():
        d = s.data
        for name, (yes, keep) in time_ranges(d).items():
            z = st.tally(dict(d, answer=yes), d["length"], keep=keep)
            z.update(who=s.subject, eligible=int(keep.sum()), answered=int((keep & yes).sum()))
            tables.setdefault(name, {})[k] = z
    out = {}
    for name, table in tables.items():
        z = balanced(table, labels)
        for q in ("eligible", "answered", "yes"):
            z[q] = sum(v[q] for v in table.values())
        out[name] = z
    if labels is not None:
        out["start"]["passes"] = good(out["start"], 0.02)
    return out
