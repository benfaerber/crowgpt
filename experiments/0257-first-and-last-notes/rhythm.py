"""Inter-onset change and its decomposition at the individual level."""

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0256-independent-sequences"))
from subjects import by, paired_stats, trains

FIELDS = [
    "slow",
    "gap",
    "duration",
    "last_vs_first",
    "last_increment",
    "up",
    "w_up",
    "ordinary_slope",
    "final_extra",
    "relative",
    "end_interval",
    "first",
    "final",
    "opening_gap",
    "opening_duration",
    "last_vs_middle",
    "length",
]


def measures(r):
    dt = r["ioi"] * 1000
    gap = r["gap"] * 1000
    width = r["duration"] * 1000
    a, b = np.diff(dt), len(dt)
    delta = dt[-1] - dt[0]
    summed = (width[-2] - width[0]) + (gap[-1] - gap[0])
    assert abs(delta - summed) < 1e-7
    x = np.arange(b) - (b - 1) / 2
    u = {
        "slow": delta,
        "gap": gap[-1] - gap[0],
        "duration": width[-2] - width[0],
        "last_vs_first": width[-1] - width[0],
        "last_increment": width[-1] - width[-2],
        "up": 0.5 + 0.5 * np.sign(np.round(delta, 4)),
        "w_up": 0.5 + 0.5 * np.sign(np.round(width[-1] - width[0], 4)),
        "ordinary_slope": (dt @ x) / (x @ x),
        "final_extra": a[-1] - np.mean(a[:-1]) if b >= 4 else np.nan,
        "relative": 100 * (dt[-1] / dt[0] - 1),
        "end_interval": (r["off"][-1] - r["off"][-2] - r["off"][1] + r["off"][0])
        * 1000,
        "first": dt[0],
        "final": dt[-1],
        "opening_gap": gap[0],
        "opening_duration": width[0],
        "last_vs_middle": width[-1] - width[1:-1].mean(),
        "length": len(width),
    }
    assert list(u) == FIELDS
    return np.array(list(u.values()))


def nested(g, keys, measure="x"):
    if not keys:
        a = np.stack([r[measure] for r in g])
    else:
        a = np.stack([nested(h, keys[1:], measure) for h in by(g, keys[0]).values()])
    good = np.isfinite(a)
    result = np.full(a.shape[1:], np.nan)
    return np.divide(np.nansum(a, 0), good.sum(0), out=result, where=good.sum(0) > 0)


def describe(g, keys=("bird", "file"), fields=FIELDS, test=False, brief=False):
    if not g:
        return {"sequences": 0}
    a = np.stack([nested(h, keys[1:]) for h in by(g, keys[0]).values()])
    out = {
        "sequences": len(g),
        "files": len(by(g, "file")),
        "birds": len(by(g, "bird")),
        "dates": len(by(g, "date")),
        "groups": len(by(g, "group")),
        "units": len(a),
    }
    for k, v in zip(fields, a.T, strict=True):
        z = v[np.isfinite(v)]
        if len(z) and (
            not brief
            or k
            in [
                "slow",
                "gap",
                "duration",
                "up",
                "last_vs_first",
                "last_increment",
                "first",
                "final",
            ]
        ):
            out[k] = paired_stats(z, test and k == "slow") if not brief else z.mean()
    if test:
        out["passes"] = (
            out["units"] >= 12 and out["slow"]["mean"] > 0 and out["slow"]["p"] < 0.05
        )
    return out


def study(h):
    return [r | {"x": measures(r)} for r in h if len(r["on"]) >= 3]


def pairset(h, m=4, limit=60):
    z = []
    for v in by(h, "file", "bird").values():
        ordered = sorted(v, key=lambda r: r["onset"])
        for a, b in itertools.pairwise(ordered):
            if a["issues"] or b["issues"] or min(a["n"], b["n"]) < m:
                continue
            if a["date"] != b["date"] or a["group"] != b["group"]:
                continue
            if not 1.0 < b["onset"] - a["end"] <= limit:
                continue
            i, j, k = a["ioi"][0] * 1000, a["ioi"][-1] * 1000, b["ioi"][0] * 1000
            z.append(
                a
                | {
                    "x": np.array(
                        [
                            i,
                            j,
                            k,
                            j - k,
                            abs(j - k) - abs(i - k),
                            0.5 + 0.5 * np.sign(round(j - k, 4)),
                        ]
                    )
                }
            )
    return describe(
        z, fields=["first", "final", "next", "drop", "first_advantage", "reset"]
    )


def length(g):
    h = {}
    for n, v in sorted(by(g, "n").items()):
        h[n] = describe(v, brief=True)
        a = [
            r | {"curve": np.array([*r["ioi"], *r["duration"], *r["gap"]]) * 1000}
            for r in v
        ]
        z = nested(a, ("bird", "file"), "curve")
        h[n].update(
            tempo_ms=z[: n - 1], width_ms=z[n - 1 : 2 * n - 1], gap_ms=z[2 * n - 1 :]
        )
    return h


def analyze(h=None):
    h = trains(keep_issues=True) if h is None else h
    good = [r for r in h if not r["issues"]]
    g = study(good)
    a = describe(g, test=True)
    out = {
        "primary": a,
        "population": {k: describe(v) for k, v in by(g, "population").items()},
        "length": length(g),
        "restart": pairset(h),
        "restart_three": pairset(h, m=3),
        "restart_ten": pairset(h, limit=10),
        "restart_unlimited": pairset(h, limit=np.inf),
    }
    strict = [
        r
        for v in by(h, "file").values()
        if len(by(v, "group", "date", "size")) == 1 and not any(r["issues"] for r in v)
        for r in v
    ]
    out["sensitivity"] = {
        "date": describe(g, keys=("date", "bird", "file")),
        "group": describe(g, keys=("group", "bird", "file")),
        "bird_date": describe(g, keys=("bird", "date", "file")),
        "all_marked": describe(
            study(
                [
                    r
                    for r in h
                    if not set(r["issues"]) & {"count", "overlap", "own_conflict"}
                ]
            )
        ),
        "whole_file": describe(study(strict)),
        "four_plus": describe([r for r in g if r["n"] >= 4]),
        "five_plus": describe([r for r in g if r["n"] >= 5]),
        "fewer_than_six": describe([r for r in g if r["n"] < 6]),
        "short_onsets": describe([r for r in g if np.max(r["ioi"]) <= 1 + 1e-8]),
        "ten_or_more_sequences": describe(
            [r for v in by(g, "bird").values() if len(v) >= 10 for r in v]
        ),
        "carrion": describe([r for r in g if r["species"] == "carrion"]),
        "equal_sequence": np.stack([r["x"] for r in g]).mean(0)[:7],
    }
    return out
