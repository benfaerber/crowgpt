import csv
import hashlib
import json
import os
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
SOURCE = DATA / "research" / "outside-finch-rain"
KEY = "004d93fb8087de149628eddaa249816f7a89932ae1939ef39e1c1cf643eb134b"
TYPES = ("Hawk", "Crow", "Blackbird")


def read(name, digest):
    path = SOURCE / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Check trial release")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@dataclass
class Visits:
    latency: np.ndarray
    female: np.ndarray
    rate: np.ndarray
    left: np.ndarray
    noise: np.ndarray
    distance: np.ndarray
    times: np.ndarray
    calendar_ok: np.ndarray


def load():
    rows = read("PredPlayback_data.csv", KEY)
    groups = defaultdict(dict)
    for r in rows:
        k = r["Bird_ID"]
        t = r["Playback"]
        assert t in TYPES and t not in groups[k]
        groups[k][t] = r
    assert len(rows) == 60 and len(groups) == 20

    def block(fn):
        return np.array([[fn(q[t]) for t in TYPES] for k, q in sorted(groups.items())])

    def field(name, cast=int):
        return block(lambda r: cast(r[name]))

    def yn(v):
        return ["absent", "present"].index(v)

    latency = field("T2RC")
    rate = field("RC_rate")
    left = field("Time_left")
    assert np.all((latency >= 0) & (latency <= 360))
    assert np.array_equal(latency < 360, field("RC", yn))
    assert np.array_equal(left, np.minimum(60, 360 - latency))
    assert (rate >= 0).all() and np.all(rate[left == 0] == 0)
    times = field("Day") * 1440 + field("Hour") * 60 + field("Min")
    ok = (field("Month") == 5).all(1)
    assert ok.sum() == 19 and np.all(np.diff(np.sort(times, axis=1), axis=1) > 0)
    return Visits(
        latency,
        field("Female", yn),
        rate,
        left,
        field("Ambient_Noise_dBA", float),
        field("DistInit_m", float),
        times,
        ok,
    )


def compare(d):
    d = np.asarray(d)
    if not len(d):
        return None
    wins = int(np.sum(d > 0))
    losses = int(np.sum(d < 0))
    n = wins + losses
    outcomes = np.array([0.0])
    for value in d[d != 0]:
        outcomes = np.concatenate([outcomes + value, outcomes - value])
    return {
        "n": len(d),
        "wins": wins,
        "losses": losses,
        "ties": len(d) - n,
        "rank": float(0.5 + 0.5 * np.sign(d).mean()),
        "mean": float(d.mean()),
        "total": float(d.sum()),
        "sign": float(binomtest(wins, n).pvalue) if n else 1.0,
        "exact": float((np.abs(outcomes) >= abs(d.sum()) - 1.0e-10).mean()),
    }


def timed(a, b):
    x = np.asarray(a)
    y = np.asarray(b)
    both = (x < 360) & (y < 360)
    return {
        "both": int(both.sum()),
        "only_first": int(((x < 360) & (y == 360)).sum()),
        "only_second": int(((x == 360) & (y < 360)).sum()),
        "neither": int(((x == 360) & (y == 360)).sum()),
        "360": compare(y - x),
        "300": compare(np.minimum(y, 300) - np.minimum(x, 300)),
        "both_time": compare((y - x)[both]),
    }


def contrast(v, i, j):
    a, b = v.latency[:, [i, j]].T
    same = v.female[:, i] == v.female[:, j]
    both = (a < 360) & (b < 360)
    full = both & (v.left[:, i] == 60) & (v.left[:, j] == 60)
    d = v.rate[:, i] - v.rate[:, j]
    return {
        "all": timed(a, b),
        "calendar_ok": timed(a[v.calendar_ok], b[v.calendar_ok]),
        "same_visibility": timed(a[same], b[same]),
        "rate_both": compare(d[both]),
        "rate_both_full": compare(d[full]),
        "first_earlier": timed(
            a[v.calendar_ok & (v.times[:, i] < v.times[:, j])],
            b[v.calendar_ok & (v.times[:, i] < v.times[:, j])],
        ),
        "second_earlier": timed(
            a[v.calendar_ok & (v.times[:, i] > v.times[:, j])],
            b[v.calendar_ok & (v.times[:, i] > v.times[:, j])],
        ),
    }


def last(t):
    # Probability the column is selected when choosing uniformly among latest visits.
    ties = t == t.max(axis=1, keepdims=True)
    return (ties / ties.sum(axis=1, keepdims=True)).mean(0).tolist()


def noise(v):
    rows = defaultdict(list)
    for t, n in zip(v.latency, v.noise, strict=True):
        values = {"all": [], "both": []}
        for i, j in combinations(np.argsort(n), 2):
            if n[i] == n[j]:
                continue
            d = t[i] - t[j]
            values["all"].append(d)
            if t[i] < 360 and t[j] < 360:
                values["both"].append(d)
        for k, u in values.items():
            if u:
                rows[k].append(np.mean(u))
    return {k: compare(u) for k, u in rows.items()}


def report(v):
    curve = np.array([(v.latency < t).sum(0) for t in range(1, 361)])
    resp = {}
    for j, name in enumerate(TYPES):
        x = v.latency[:, j]
        y = v.rate[:, j]
        both = x < 360
        full = v.left[:, j] == 60
        resp[name] = {
            "started": int(both.sum()),
            "seconds_gained": float((360 - x).mean()),
            "visible": int(v.female[:, j].sum()),
            "visible_started": int(v.female[both, j].sum()),
            "cumulative": curve[:, j].tolist(),
            "full_after": sorted(y[full].tolist()),
            "partial_after": [
                [int(a), int(b)] for a, b in zip(v.left[both & ~full, j], y[both & ~full], strict=True)
            ],
            "latency_if_started": sorted(x[both].tolist()),
        }
    return {
        "trials": resp,
        "pairs": {TYPES[i] + "_" + TYPES[j]: contrast(v, i, j) for i, j in combinations(range(3), 2)},
        "last_360": last(v.latency),
        "last_300": last(np.minimum(v.latency, 300)),
        "noise": noise(v),
        "responses_per_territory": np.bincount((v.latency < 360).sum(1), minlength=4).tolist(),
    }


def main():
    out = report(load())
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
