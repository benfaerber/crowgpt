"""Verify the correspondence key and re-score with matched starts only."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0400-which-way")]
import arrow_audit as audit  # isort: skip

from functools import lru_cache

import align as a
import numpy as np

CACHE = audit.c.ROOT / "data" / HERE.relative_to(audit.c.ROOT)


@lru_cache(maxsize=32)
def session(k):
    with np.load(audit.sd.files()[k], allow_pickle=False) as f:
        return {k: f[k] for k in ("names", "day", "t", "end", "side", "segment")}


def slices(d, who):
    index = d["names"].tolist().index(who)
    return {
        day: np.flatnonzero((d["day"] == day) & (d["side"] == index))
        for day in np.unique(d["day"]).tolist()
    }


def only(sid, who):
    d = session(sid)
    return {k: d["t"][v] / 1e6 for k, v in slices(d, who).items()}


def choose(xs, ys):
    return sorted(((a.identify(values, ys), k) for k, values in xs.items()), reverse=True)


def build(source, voice, replay, track):
    x, y = session(source), session(replay)
    i, j = slices(x, voice), slices(y, track)
    matched = []
    latency = []
    periods = {}
    empty = np.array([], int)
    for day in sorted(i.keys() | j.keys()):
        li = i.get(day, empty)
        rj = j.get(day, empty)
        left, right, error, report = a.align_day(x["t"][li] / 1e6, y["t"][rj] / 1e6)
        matched.append(np.column_stack([li[left], rj[right]]))
        latency.append(error)
        periods[day] = report
    ii, jj = np.vstack(matched).T
    assert len(np.unique(ii)) == len(ii) and len(np.unique(jj)) == len(jj)
    assert (np.diff(ii) > 0).all() and (np.diff(jj) > 0).all()
    assert np.all(x["day"][ii] == y["day"][jj])
    residual = np.concatenate(latency)
    summary = {
        k: sum(m[k] for m in periods.values())
        for k in ("x", "y", "at_20", "at_50", "at_100", "held", "ambiguous")
    }
    u = (x["end"] - x["t"])[ii] / 1e6
    v = (y["end"] - y["t"])[jj] / 1e6
    ok = np.isfinite(u) & np.isfinite(v)
    if len(ii) > 1 and u[ok].std() > 0 and v[ok].std() > 0:
        summary.update(
            duration_r=float(np.corrcoef(u[ok], v[ok])[0, 1]),
            duration_median_error=float(np.median(abs(u[ok] - v[ok]))),
            error=np.quantile(np.abs(residual), [0.5, 0.95]).tolist(),
        )
    summary["days"] = periods
    return (ii, jj), summary


def transfer(d, other, periods):
    """Map original recipient onsets, without matching, for the leakage check."""
    out = {}
    for k, indices in slices(d, other).items():
        line = periods[k]["line"]
        if line is not None:
            out[k] = (1 + line[1]) * d["t"][indices] / 1e6 + line[0]
    return out


def score(d, stimulus, matched, remove=None):
    src = d["names"].tolist().index(stimulus)
    alive = d["side"] != src
    if remove is not None:
        for day, reference in remove.items():
            if not len(reference):
                continue
            index = np.flatnonzero((d["day"] == day) & alive)
            obs = d["t"][index] / 1e6
            close = abs(obs - reference[a.nearest(obs, reference)]) <= 0.1
            alive[index[close]] = False
    mask = alive.copy()
    mask[matched] = True
    voices = audit.ls.compare(*(d[k][mask] for k in ("t", "side", "segment")))
    receiver, st = voices[1 - src], voices[src]
    assert all(v["matched"] > 0 for v in voices)
    return {
        "listener": receiver["excess"],
        "stimulus": st["excess"],
        "counts": [receiver["matched"], st["matched"]],
        "difference": receiver["excess"] - st["excess"],
        "minimum": min(receiver["excess"], st["excess"]),
        "removed": int(np.sum(d["side"] != src) - alive.sum()),
    }


def summary(row):
    keys = ("x", "y", "at_20", "at_50", "at_100", "held", "ambiguous")
    out = {k: sum(v["aligned"][k] for v in row.values()) for k in keys}
    out["n"] = len(row)
    out["identified"] = sum(r["rank"] == 1 for r in row.values())
    out["next_fit"] = sum(r["other"]["at_50"] for r in row.values())
    for k in ("replayed", "drop_leak", "original"):
        d = np.array(
            [
                [v[k][col] for col in ("listener", "stimulus", "difference", "minimum", "removed")]
                for v in row.values()
            ]
        )
        out[k] = {
            "listener": float(d[:, 0].mean()),
            "stimulus": float(d[:, 1].mean()),
            "mean_difference": float(d[:, 2].mean()),
            "listener_larger": int((d[:, 2] > 0).sum()),
            "weak": float(d[:, 3].mean()),
            "discarded": int(d[:, 4].sum()),
        }
    sources = sorted({v["source"] for v in row.values()})
    out["by_source"] = {}
    for tag in ("replayed", "drop_leak"):
        out["by_source"][tag] = audit.ps.signs(
            [
                np.mean(
                    [
                        v["original"]["minimum"] - v[tag]["minimum"]
                        for v in row.values()
                        if v["source"] == sid
                    ]
                )
                for sid in sources
            ]
        )
    return out
