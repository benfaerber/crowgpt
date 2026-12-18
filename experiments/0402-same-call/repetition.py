"""Cross-presentation agreement in which individual starts elicit replies."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0401-replay-clocks")]
import replay_clocks as b  # isort: skip

import json

import numpy as np
import pairsets as ps


def responses(d, start):
    """Use original clocks and all starts for coverage even if a call has no match."""
    t, y, g = (d[k] for k in ("t", "side", "segment"))
    padding = max(1_000_000, int(np.ptp(t)) + 100_000_000)
    time = t + g * padding
    assert np.all(np.diff(time) >= 0)
    last = np.searchsorted(g, g[start], side="right") - 1
    next_idx = np.minimum(start + 1, last)
    eligible = (start > 0) & (g[start] == g[start - 1]) & (t[start] - t[start - 1] >= 2_000_000)
    eligible &= (t[last] - t[start] >= 800_000) & (t[next_idx] != t[start])
    side = y[start[0]]
    assert np.all(y[start] == side)
    same = time[y == side]
    other = np.flatnonzero(y != side)
    v = np.searchsorted(time[other], time[start])
    n = np.searchsorted(same, time[start], side="right")
    latency = np.r_[time[other], 10**17][v] - time[start]
    repeat = np.r_[same, 10**17][n] - time[start]
    return {
        "use": eligible,
        "answered": (latency >= 100_000) & (latency <= 800_000),
        "point": np.r_[other, -1][v],
        "delay": latency,
        "isolated": repeat > 800_000,
    }


def project(x, days):
    converted = np.full(len(x["t"]), np.nan)
    for k, session in days.items():
        coeff = session["line"]
        if coeff is None:
            continue
        rows = x["day"] == int(k)
        converted[rows] = coeff[0] + (1 + coeff[1]) * x["t"][rows] / 1e6
    return converted


def leak_diagnostics(x, y, transfer, xi, yi):
    """Nearest other original participant, independently of the responses analyzed."""
    near = np.full(len(y["t"]), np.inf)
    diff = np.full_like(near, np.nan)
    for day in np.unique(y["day"]):
        original = np.flatnonzero((x["day"] == day) & (x["side"] != xi) & np.isfinite(transfer))
        replay = np.flatnonzero((y["day"] == day) & (y["side"] != yi))
        if not len(original) or not len(replay):
            continue
        u = y["t"][replay] / 1e6
        j = original[b.a.nearest(u, transfer[original])]
        near[replay] = abs(u - transfer[j])
        diff[replay] = abs((x["end"] - x["t"])[j] - (y["end"] - y["t"])[replay]) / 1e6
    hist = np.histogram(near, np.arange(16) * 0.02)[0]
    return near <= 0.1, hist, diff[near <= 0.02], diff[(near > 0.1) & (near <= 0.3)]


def rows(replay, source, days):
    x, y = b.session(source), b.session(replay)
    with np.load(b.CACHE / f"index-{replay}.npz", allow_pickle=False) as data:
        i, j = data["original"], data["playback"]
    assert np.all(x["day"][i] == y["day"][j])
    projected = project(x, days)
    error = abs(projected[i] - y["t"][j] / 1e6)
    assert np.all(error <= 0.05000001)
    leak, hist, same, outer = leak_diagnostics(x, y, projected, x["side"][i[0]], y["side"][j[0]])
    a, bird = responses(x, i), responses(y, j)
    use = a["use"] & bird["use"]
    duplicate = bird["answered"] & leak[bird["point"]]
    output = {
        "day": x["day"][i],
        "time": x["t"][i],
        "duration": (x["end"] - x["t"])[i],
        "index": i,
        "other": j,
        "old": a["answered"],
        "new": bird["answered"],
        "isolated": a["isolated"] & bird["isolated"],
        "precise": error <= 0.02000001,
        "near": duplicate,
        "first_lag": a["delay"],
        "next_lag": bird["delay"],
    }
    return {k: v[use] for k, v in output.items()}, (hist, same, outer)


def contrast(d, seconds=600, length=False, isolated=False, precise=False, drop=False):
    """Harmonic sample size times within-block difference in answer rates."""
    take = np.ones(len(d["time"]), bool)
    if precise:
        take &= d["precise"]
    if isolated:
        take &= d["isolated"]
    u = d["old"][take]
    v = d["new"][take].copy()
    if drop:
        v &= ~d["near"][take]
    columns = [d["day"]]
    if seconds:
        columns.append(d["time"] // (seconds * 1_000_000))
    if length:
        columns.append(d["duration"] // 50_000)
    _, ix = np.unique(np.column_stack(columns)[take], axis=0, return_inverse=True)
    n0 = np.bincount(ix, weights=~u)
    n1 = np.bincount(ix, weights=u)
    keep = (n1 > 0) & (n0 > 0)
    support = keep[ix]
    out = {
        "n": len(ix),
        "both": int((u & v).sum()),
        "old": int(u.sum()),
        "new": int(v.sum()),
        "blocks": int(keep.sum()),
        "used": int(support.sum()),
        "eligible_answered": int(u[support].sum()),
    }
    if keep.any():
        r0 = np.bincount(ix, weights=(~u) & v)[keep] / n0[keep]
        r1 = np.bincount(ix, weights=u & v)[keep] / n1[keep]
        weight = (n1 * n0 / (n1 + n0))[keep]
        out.update(
            high=float(np.average(r1, weights=weight)),
            low=float(np.average(r0, weights=weight)),
            gain=float(np.average(r1 - r0, weights=weight)),
        )
    return out


def together(table, labels):
    def balanced(k):
        keys = sorted({labels[s][k] for s in table})
        return ps.signs(
            [np.mean([v["gain"] for s, v in table.items() if labels[s][k] == key]) for key in keys]
        )

    edges = {s: ("original" + str(labels[s][0]), "new" + labels[s][1]) for s in table}
    subset = ps.disjoint(edges)
    return {
        "source": balanced(0),
        "recipient": balanced(1),
        "disjoint": ps.signs([table[s]["gain"] for s in subset]),
        "ids": list(subset),
    }


def results(data, same, labels, **kwargs):
    scores = {k: contrast(v, **kwargs) for k, v in data.items() if labels[k][2] == same}
    valid = {k: v for k, v in scores.items() if "gain" in v}
    out = together(valid, labels)
    out.update(
        {
            k: sum(v[k] for v in scores.values())
            for k in ("n", "used", "blocks", "both", "old", "new", "eligible_answered")
        }
    )
    out["sessions"] = scores
    for key in ("high", "low"):
        if valid:
            out[key] = together({s: {"gain": v[key]} for s, v in valid.items()}, labels)["source"][
                "mean"
            ]
    z = out["source"]
    out["passes"] = bool(
        z["n"] >= 6 and z["mean"] >= 0.02 and z["p"] <= 0.05 and z["positive"] > z["n"] / 2
    )
    return out


def inputs():
    design, _ = b.audit.sd.book()
    studies = b.audit.replay_map()
    info = json.loads((b.HERE / "results.json").read_text())["sessions"]
    data, leak, labels = {}, {}, {}
    for replay, (source, voice, other) in sorted(studies.items()):
        individual = design[replay][1][0]
        labels[replay] = source, individual, individual == other
        z = info[str(replay)]
        assert z["source"] == source and z["rank"] == 1
        data[replay], leak[replay] = rows(replay, source, z["aligned"]["days"])
    return data, leak, labels
