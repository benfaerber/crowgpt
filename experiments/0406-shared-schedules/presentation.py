"""Infer occupied and unoccupied playback slots using other sessions."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import study_design as sd  # isort: skip

import itertools
from dataclasses import dataclass

import numpy as np
from scipy.signal import correlate

CACHE = sd.c.ROOT / "data" / HERE.relative_to(sd.c.ROOT)
GROUPS = ((2001, 2002, 2004, 2005, 2007, 2008, 2009, 2011, 2012), (2013, 2014, 2015), (2003, 2016, 2017))
MAX_ERROR = 0.08


def donors(k):
    if k == 2010:
        return GROUPS[1]
    return next(t for t in GROUPS if k in t)


def period(k):
    return 1.0 if k < 2007 else 0.5


@dataclass
class Stripe:
    sid: int
    index: int
    segment: int
    time: np.ndarray
    slots: np.ndarray
    step: float


def calibrate(times, step, center):
    """Predict a regular clock, rejecting starts far from its grid."""
    u = times - center
    slope = step * 1.000029
    phase = np.angle(np.mean(np.exp(2j * np.pi * u / slope))) / (2 * np.pi) * slope
    for limit in (0.125, 0.08, 0.05, 0.035):
        idx = np.rint((u - phase) / slope).astype(int)
        error = u - idx * slope
        near = np.abs(error - phase) < limit
        if near.sum() < 8 or np.ptp(idx[near]) < 10:
            break
        x = idx[near]
        t = u[near]
        slope = np.clip(
            np.dot(x - x.mean(), t - t.mean()) / np.sum((x - x.mean()) ** 2),
            step * 0.9999,
            step * 1.00015,
        )
        phase = np.median(t - slope * x)
    return center + phase, slope


def marks(x, base, step):
    i = np.rint((x - base) / step).astype(int)
    return i, np.abs(x - (base + i * step))


def regular(x, step):
    a, b = calibrate(x, step, x.mean())
    index, error = marks(x, a, b)
    z = np.zeros(np.ptp(index) + 1, bool)
    z[index[error <= MAX_ERROR] - index[0]] = True
    return z


def split(sid, t, segment):
    cuts = (np.diff(t) >= 240) | (np.diff(segment) != 0)
    pieces = np.split(np.arange(len(t)), np.flatnonzero(cuts) + 1)
    runs = []
    for group in pieces:
        if len(group) < 150:
            continue
        x = t[group]
        if np.ptp(x) < 900:
            continue
        step = period(sid)
        runs.append(Stripe(sid, len(runs), int(segment[group[0]]), x, regular(x, step), step))
    return runs


def read():
    tab, listener, paths, _ = sd.load()
    people = {k: v[0] for k, (a, v) in tab.items() if a == "random"}
    stripes = {}
    counts = {}
    for k in people:
        with np.load(paths[k], allow_pickle=False) as r:
            select = r["side"] != listener[k]
            times = r["t"][select] / 1e6
            segment = r["segment"][select]
        stripes[k] = split(k, times, segment)
        counts[k] = len(times)
    return people, stripes, counts


def candidate(target, training, ref):
    """Target index i and reference i minus lag. Never inspect a held-out start."""
    known = target & training
    if known.sum() < 12 or ref.sum() < 12:
        return None
    # Only the peak is a candidate. Reject weak fits and short overlaps.
    overlap = correlate(known.astype(float), ref.astype(float), method="fft")
    h = overlap.argmax()
    lag = int(h) - len(ref) + 1
    a, b = max(0, lag), min(len(target), len(ref) + lag)
    q = ref[a - lag : b - lag]
    n = int(known[a:b].sum())
    m = int((q & training[a:b]).sum())
    hits = int((known[a:b] & q).sum())
    if hits < 12:
        return None
    score = 2 * hits / (n + m)
    if score < 0.67:
        return None
    return score, hits, lag, a, b, q


def vote(y, training, others):
    """At most one contribution per donor session and target slot."""
    support = np.zeros(len(y), np.int16)
    yes = np.zeros(len(y), np.int16)
    total = np.zeros(len(y), float)
    agree = np.zeros(len(y), float)
    for runs in others:
        confidence = np.zeros(len(y))
        decision = np.zeros(len(y), bool)
        for run in runs:
            match = candidate(y, training, run.slots)
            if match is None:
                continue
            score, _, _, a, b, q = match
            take = confidence[a:b] < score
            confidence[a:b][take] = score
            decision[a:b][take] = q[take]
        w = confidence**4
        support += w > 0
        yes += decision
        total += w
        agree += w * decision
    pred = agree * 2 > total
    return pred, support, yes


def parity(t, side, guard=4):
    return ((t // 90).astype(int) % 2 == side) & (t % 90 >= guard) & (t % 90 < 90 - guard)


def fold(raw, a, b, step, hold, others):
    # Nominal chunk boundaries are determined before fitting either clock.
    x = raw[(raw >= a) & (raw < b)]
    train = x[parity(x, 1 - hold)]
    if len(train) < 12:
        return None
    base, delta = calibrate(train, step, (a + b) / 2)
    g = np.arange(np.ceil((a - base) / delta), np.ceil((b - base) / delta), dtype=int)
    t = base + g * delta
    calibration = parity(t, 1 - hold)
    yi, err = marks(train, t[0], delta)
    known = np.zeros(len(t), bool)
    ix = (err <= MAX_ERROR) & (yi >= 0) & (yi < len(t))
    known[yi[ix]] = True
    pred, support, votes = vote(known, calibration, others)
    # Only now release the target held-out detections.
    yi, err = marks(x, t[0], delta)
    valid = (yi >= 0) & (yi < len(t))
    hits = np.bincount(yi[valid], minlength=len(t))
    error = np.full(t.shape, np.inf)
    np.minimum.at(error, yi[valid], err[valid])
    return {
        "time": np.rint(t * 1e6).astype(np.int64),
        "score": parity(t, hold),
        "pred": pred,
        "support": support,
        "votes": votes,
        "detections": hits,
        "error": error,
        "step": np.full(len(t), step),
    }


def session(k, people, stripes, other_speed=False):
    refs = [
        stripes[s]
        for s in donors(k)
        if people[s] != people[k] and (not other_speed or period(s) != period(k))
    ]
    assert refs
    batches = []
    for r in stripes[k]:
        n = max(1, round((np.ptp(r.time) - 120) / 1200))
        cuts = np.linspace(r.time[0] + 60, r.time[-1] - 60, n + 1)
        for a, b in itertools.pairwise(cuts):
            for hold in (0, 1):
                v = fold(r.time, a, b, r.step, hold, refs)
                if v is None:
                    continue
                size = len(v["time"])
                v.update(
                    segment=np.full(size, r.segment),
                    stripe=np.full(size, r.index),
                    piece=np.full(size, len(batches)),
                )
                batches.append(v)
    return {key: np.concatenate([v[key] for v in batches]) for key in batches[0]}


def summary(d, raw, runs):
    q = d["score"] & (d["support"] > 0)
    p = d["pred"]
    e = d["error"]
    h = d["detections"]
    tp = int((q & p & (e <= MAX_ERROR)).sum())
    obs = int(h[q].sum())
    expected = int(p[q].sum())
    result = {
        "raw": raw,
        "runs": runs,
        "covered": obs,
        "all_slots": int(d["score"].sum()),
        "covered_slots": int(q.sum()),
        "voters": np.bincount(d["support"][q]).tolist(),
        "predictions": expected,
        "true_positive": tp,
        "predictive_value": tp / max(1, expected),
        "recovery": tp / max(1, obs),
        "tolerance": {str(ms): int((q & p & (e <= ms / 1e3)).sum()) for ms in [20, 40, 80, 160]},
        "occupied_in_predicted_silence": int((q & ~p & (e <= MAX_ERROR)).sum()),
        "multiple": int(np.maximum(0, h[q] - 1).sum()),
    }
    result["pass"] = bool(min(result["predictive_value"], result["recovery"]) >= 0.90)
    return result


def save(k, data, root=CACHE):
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"schedule-{k}.npz"
    temp = path.with_suffix(".temp.npz")
    np.savez_compressed(temp, **data)
    temp.replace(path)


def load(k, root=CACHE):
    with np.load(root / f"schedule-{k}.npz", allow_pickle=False) as f:
        return dict(f)
