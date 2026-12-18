"""Natural stimuli measured before the replay, never on the reply recording."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0402-same-call")]
import repetition as rep  # isort: skip

from dataclasses import dataclass

import numpy as np
from scipy.stats import rankdata

b = rep.b
KEYS = b.audit.c.FEATURES


@dataclass
class Set:
    sid: int
    subject: str
    exclude: set
    data: dict


def rank(x):
    """Columnwise ranks in [-1,1], ties averaged. No missingness indicator."""
    x = np.where(np.isfinite(x), x, np.nan)
    denominator = np.maximum(1, np.isfinite(x).sum(0) - 1)
    y = (rankdata(x, axis=0, nan_policy="omit") - 1) * 2 / denominator - 1
    y[:, np.isfinite(x).sum(0) < 2] = 0
    return np.nan_to_num(y)


def previous_end(d):
    out = np.zeros(len(d["t"]), np.int64)
    start = np.r_[0, np.flatnonzero(np.diff(d["segment"])) + 1]
    for l, h in zip(start, np.r_[start[1:], len(out)], strict=True):
        out[l] = -(10**15)
        out[l + 1 : h] = np.maximum.accumulate(d["end"][l : h - 1])
    return out


def guard(d, ix):
    t = d["t"]
    following = np.minimum(ix + 1, len(t) - 1)
    return (t[ix] - previous_end(d)[ix] >= 50_000) & (t[following] - t[ix] >= 250_000)


def prepare(x, y, i, j):
    """Align original stimulus features with new responses. Training uses x is y."""
    old = rep.responses(x, i)
    new = rep.responses(y, j)
    duration = x["end"][i] - x["t"][i]
    use = (
        old["use"]
        & new["use"]
        & guard(x, i)
        & guard(y, j)
        & (duration >= 50_000)
        & (duration <= 200_000)
    )
    # No outcome variable is used for eligibility except the 250 ms clearance.
    return {
        "old": old["answered"][use],
        "answer": new["answered"][use],
        "lag": new["delay"][use],
        "isolated": old["isolated"][use] & new["isolated"][use],
        "original": i[use],
        "heard": j[use],
        "recipient": new["point"][use],
        "time": x["t"][i[use]],
        "day": x["day"][i[use]],
        "length": duration[use],
        "features": x["features"][i[use]],
    }


def load(path):
    with np.load(path, allow_pickle=False) as f:
        return {k: f[k] for k in ("names", "day", "t", "end", "side", "segment", "features")}


def read():
    design, listener, paths, _ = b.audit.sd.load()
    mapping = b.audit.replay_map()
    train = {}
    test = {}
    labels = {}
    for sid, (kind, people) in design.items():
        if kind in ("fixed", "random"):
            x = load(paths[sid])
            idx = np.flatnonzero(x["side"] != listener[sid])
            assert x["names"][listener[sid]] == people[0]
            train[sid] = Set(sid, people[0], set(), prepare(x, x, idx, idx))
        if kind == "yoked":
            source, who, other = mapping[sid]
            if other == people[0]:
                continue
            x, y = load(paths[source]), load(paths[sid])
            with np.load(b.CACHE / f"index-{sid}.npz", allow_pickle=False) as f:
                i, j = f["original"], f["playback"]
            assert np.all(x["names"][x["side"][i]] == who)
            assert np.all(y["side"][j] != listener[sid])
            assert np.array_equal(x["day"][i], y["day"][j])
            assert len({who, other, people[0]}) == 3
            test[sid] = Set(sid, people[0], {who, other, people[0]}, prepare(x, y, i, j))
            labels[sid] = source, people[0], False
    assert len(train) == 30 and len(test) == 13
    return train, test, labels


def blocks(d, seconds=600, band=False):
    columns = [d["day"], d["time"] // (seconds * 1_000_000)]
    if band:
        columns.append(d["length"] // 20_000)
    return np.unique(np.column_stack(columns), axis=0, return_inverse=True)[1]


def groups(d, seconds=600, band=False, keep=None):
    ix = blocks(d, seconds, band)
    if keep is None:
        keep = np.ones(len(ix), bool)
    included = np.flatnonzero(keep)
    if not len(included):
        return
    codes = ix[included]
    assert (np.diff(ix) >= 0).all() or band
    order = included[np.argsort(codes, kind="stable")] if band else included
    for idx in np.split(order, np.flatnonzero(np.diff(ix[order])) + 1):
        pos = d["answer"][idx]
        yes, no = idx[pos], idx[~pos]
        if len(yes) and len(no):
            yield yes, no, len(yes) * len(no) / len(idx)


def contrast(d):
    z = rank(d["features"])
    rows = []
    weights = []
    for yes, no, w in groups(d):
        rows.append(z[yes].mean(0) - z[no].mean(0))
        weights.append(w)
    return np.average(rows, weights=weights, axis=0) if rows else None


def combine(train, vectors, omit):
    listeners = sorted({v.subject for v in train.values()} - set(omit))
    by = []
    for key in listeners:
        scores = [vectors[k] for k, s in train.items() if s.subject == key and vectors[k] is not None]
        if scores:
            by.append(np.mean(scores, axis=0))
    assert by
    return np.mean(by, axis=0), len(by)


def tally(d, z, seconds=600, band=False, keep=None):
    wins = []
    weights = []
    n = m = 0
    for yes, no, w in groups(d, seconds, band, keep):
        # Average midrank AUC, computed from sorted negatives to avoid a quadratic table.
        x = np.sort(z[no])
        left = np.searchsorted(x, z[yes], side="left")
        right = np.searchsorted(x, z[yes], side="right")
        wins.append(float(np.mean((left + right) / (2 * len(x)))))
        weights.append(w)
        n += len(yes) + len(no)
        m += len(yes)
    out = {"n": n, "yes": m, "blocks": len(wins)}
    if n:
        out["score"] = float(np.average(wins, weights=weights))
        out["gain"] = out["score"] - 0.5
    return out


def summarize(table, labels, baseline=None):
    delta = {s: v for s, v in table.items() if "score" in v}
    if baseline is not None:
        delta = {
            s: {"gain": v["score"] - baseline[s]["score"]}
            for s, v in delta.items()
            if "score" in baseline[s]
        }
    result = rep.together(delta, labels)
    result.update(
        n=sum(x["n"] for x in table.values()),
        yes=sum(x["yes"] for x in table.values()),
        sessions=table if baseline is None else delta,
    )
    return result


def predict(train, test, labels):
    vectors = {k: contrast(s.data) for k, s in train.items()}
    center, n = combine(train, vectors, set())
    audit = {
        "train_rows": sum(len(t.data["time"]) for t in train.values()),
        "train_listeners": n,
        "weights": dict(zip(KEYS, center.tolist(), strict=True)),
        "test_rows": sum(len(t.data["time"]) for t in test.values()),
        "folds": {},
    }
    tests = {}
    for sid, s in test.items():
        w, n = combine(train, vectors, s.exclude)
        d = s.data
        report = {
            "training_subjects": n,
            "largest": KEYS[np.argmax(abs(w))],
            "opportunities": len(d["answer"]),
            "responded": int(d["answer"].sum()),
        }
        audit["folds"][sid] = report
        z = rank(d["features"])
        q = z @ w
        top = np.argmax(abs(w))
        previous = np.r_[False, np.diff(d["day"]) == 0]
        variants = {
            "primary": (q, {}),
            "duration": (d["length"], {}),
            "largest": (z[:, top] * np.sign(w[top]), {}),
            "no_duration": (z[:, 1:] @ w[1:], {}),
            "match_duration": (q, {"band": True}),
            "brief": (q, {"seconds": 120}),
            "isolated": (q, {"keep": d["isolated"]}),
            "unanswered": (q, {"keep": ~d["old"]}),
            "previous": (np.roll(q, 1), {"keep": previous}),
        }
        for name, (score, kwargs) in variants.items():
            tests.setdefault(name, {})[sid] = tally(d, score, **kwargs)
    results = {name: summarize(values, labels) for name, values in tests.items()}
    results["over_duration"] = summarize(tests["primary"], labels, tests["duration"])
    z = results["primary"]["source"]
    passed = bool(z["n"] >= 6 and z["mean"] >= 0.08 and z["p"] <= 0.05 and z["positive"] * 2 > z["n"])
    extra = results["over_duration"]["source"]
    return {
        "audit": audit,
        "passes": passed,
        "beats_length": bool(passed and extra["mean"] >= 0.03 and extra["p"] <= 0.05),
        **results,
    }
