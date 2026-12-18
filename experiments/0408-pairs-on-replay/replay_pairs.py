"""Test a fixed response window against projected natural playbacks."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0402-same-call")]
import repetition as rep  # isort: skip

import json
from dataclasses import dataclass

import numpy as np

B = rep.b


@dataclass
class Day:
    time: np.ndarray
    delay: np.ndarray
    length: np.ndarray
    length_b: np.ndarray
    t: np.ndarray
    single: np.ndarray
    pair: np.ndarray
    confirmed: np.ndarray
    replies: np.ndarray
    clean: np.ndarray
    observed_before: np.ndarray | None = None


def available(d, mask, left, right):
    """Whole window must fit inside one covered segment."""
    t = d["t"][mask]
    g = d["segment"][mask]
    assert (np.diff(t) >= 0).all()
    i = np.searchsorted(t, left, side="right") - 1
    j = np.searchsorted(t, right, side="left")
    return (i >= 0) & (j < len(t)) & (g[i] == g[np.minimum(j, len(g) - 1)])


def assign(x, y, which, speaker, recipient, ix, line, separation=500_000):
    mx = x["day"] == which
    my = y["day"] == which
    rows = np.flatnonzero(mx & (x["side"] == speaker))
    t = x["t"][rows]
    projected = np.rint(line[0] * 1e6 + (1 + line[1]) * x["t"][mx]).astype(int)
    start = projected[x["side"][mx] == speaker]
    prev = np.r_[10**15, np.diff(t)]
    gap = np.r_[np.diff(t), 10**15]
    length = (x["end"] - x["t"])[rows]
    both = (gap >= separation - 100_000) & (gap <= separation + 100_000) & (np.roll(gap, -1) > 800_000)
    clearance = separation + 900_000
    solo = gap > clearance
    # Use the actual projected spacing for A-only comparisons.
    delay = np.where(both, np.roll(start, -1) - start, 0)
    end = np.where(both, t + gap + 800_000, t + clearance)
    replay_end = np.where(both, start + delay + 800_000, start + clearance + 100)
    ok = (
        (prev >= 2_000_000)
        & available(x, mx, t - 2_000_000, end)
        & available(y, my, start - 2_000_000, replay_end)
    )
    known = np.isin(rows, ix)
    confirmed = known & ((~both) | np.roll(known, -1))
    replies = y["t"][my & (y["side"] == recipient)]
    other = projected[x["side"][mx] != speaker]
    filtered = replies
    if len(other) and len(replies):
        filtered = replies[abs(replies - other[B.a.nearest(replies, other)]) > 100_000]
    run_times = y["t"][my]
    g = y["segment"][my]
    ref = np.clip(np.searchsorted(run_times, start), 0, len(g) - 1)
    first = np.searchsorted(g, g[ref])
    return Day(
        t,
        delay,
        length,
        np.roll(length, -1),
        start,
        solo & ok,
        both & ok,
        confirmed,
        replies,
        filtered,
        start - run_times[first],
    )


def read(separation=500_000):
    design, listener, _, _ = B.audit.sd.load()
    stats = json.loads((B.HERE / "results.json").read_text())["sessions"]
    data = {}
    labels = {}
    for k, (s, who, other) in B.audit.replay_map().items():
        subject = design[k][1][0]
        if subject == other:
            continue
        labels[k] = (s, subject, False)
        x, y = B.session(s), B.session(k)
        with np.load(B.CACHE / f"index-{k}.npz", allow_pickle=False) as ids:
            ix = ids["original"]
        speaker = list(x["names"]).index(who)
        data[k] = [
            assign(x, y, int(day), speaker, listener[k], ix, u["line"], separation)
            for day, u in stats[str(k)]["aligned"]["days"].items()
            if u["line"] is not None
        ]
    assert len(data) == 13
    return data, labels


def outcome(t, start, a, b):
    return np.searchsorted(t, start + a) < np.searchsorted(t, start + b, side="right")


def compare(d, lo=250_000, hi=800_000, guard=None):
    pairs = d.pair.copy()
    singles = d.single.copy()
    if guard == "confirmed":
        pairs &= d.confirmed
        singles &= d.confirmed
    t = d.clean if guard == "clean" else d.replies
    binning = d.time // (600_000_000 if guard == "ten" else 1_800_000_000)
    baseline = outcome(t, d.t, -200_000 - (hi - lo), -200_000)
    solo = outcome(t, d.t, lo, hi)
    pair = outcome(t, d.t + d.delay, lo, hi)
    summary = []
    for label in np.unique(binning[pairs]):
        controls = np.flatnonzero(singles & (binning == label))
        if len(controls) < 5:
            continue
        for i in np.flatnonzero(pairs & (binning == label)):
            a = b = controls
            if guard == "length":
                a = controls[abs(d.length[controls] - d.length[i]) <= 20_000]
                b = controls[abs(d.length[controls] - d.length_b[i]) <= 20_000]
                if min(len(a), len(b)) < 5:
                    continue
            first = outcome(t, d.t[a] + d.delay[i], lo, hi).mean()
            second = solo[b].mean()
            both = float(pair[i])
            base1 = baseline[a].mean()
            base2 = baseline[b].mean()
            base3 = float(baseline[i])
            empty = (base1 + base2 + base3) / 3
            value = both - first - second + empty
            if guard == "subtract":
                value = (both - base3) - (first - base1) - (second - base2)
            summary.append([empty, second, first, both, value, base1, base2, base3])
    return summary


def session(days, lo, hi, guard):
    rows = [v for day in days for v in compare(day, lo, hi, guard)]
    if not rows:
        return {"n": 0}
    m = np.mean(rows, axis=0)
    return {"n": len(rows), "rates": m[:4].tolist(), "gain": float(m[4]), "pre": m[5:].tolist()}


def report(data, labels, lo=250_000, hi=800_000, guard=None):
    table = {k: session(days, lo, hi, guard) for k, days in data.items()}
    counts = {
        s: sum(v["n"] for k, v in table.items() if labels[k][0] == s) for s, _, _ in labels.values()
    }
    kept = {k: v for k, v in table.items() if v["n"] > 0 and counts[labels[k][0]] >= 10}
    z = rep.together(kept, labels)
    z.update(
        eligible_pairs=sum(v["n"] for v in table.values()),
        pairs=sum(v["n"] for v in kept.values()),
        sessions=table,
        by_source=counts,
    )

    def means(name):
        groups = sorted({labels[k][0] for k in kept})
        if groups:
            return np.mean(
                [
                    np.mean([v[name] for k, v in kept.items() if labels[k][0] == s], axis=0)
                    for s in groups
                ],
                axis=0,
            ).tolist()
        return []

    z.update(rates=means("rates"), pre=means("pre"))
    return z


def calculate(data, labels):
    out = {
        "starts": {
            "pairs": sum(int(d.pair.sum()) for days in data.values() for d in days),
            "singles": sum(int(d.single.sum()) for days in data.values() for d in days),
        }
    }
    for k, lo, hi in [
        ("late", 250, 800),
        ("full", 100, 800),
        ("early", 100, 250),
        ("middle", 300, 500),
        ("tail", 500, 800),
    ]:
        out[k] = report(data, labels, lo * 1000, hi * 1000 - int(k in ("early", "middle")))
    for k in ("confirmed", "clean", "subtract", "ten", "length"):
        out[k] = report(data, labels, guard=k)
    z = out["late"]["source"]
    out["passes"] = bool(
        z["n"] >= 6
        and z["mean"] >= 0.02
        and z["positive"] * 2 > z["n"]
        and z["p"] <= 0.05
        and out["late"]["recipient"]["mean"] > 0
    )
    return out
