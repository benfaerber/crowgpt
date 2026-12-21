"""A prospectively specified contrast on approximate contact landmarks."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))

# isort: split
from paired import SPAN, compare, holm, select, summary


def changes(g, kind="D", inside=False, after=False):
    out = []
    for r in g:
        if r["kind"] != kind or r["missing"]:
            continue
        values = []
        centers = r["t"] + SPAN / 2
        for t in r["contacts"]:
            if any(t - 1.5 <= x < t for x in r["contacts"]):
                continue
            d = (centers - t) * (1 if after else -1)
            approach = (d >= 0.55 - 1e-7) & (d <= 1.05 + 1e-7)
            now = np.abs(d) <= 0.20 + 1e-7
            if inside:
                approach &= select(r, "active", centers=True)
            if min(approach.sum(), now.sum()) < 2:
                continue
            values.append(compare(r["s"][approach], r["s"][now]))
        if values:
            out.append(r | {"values": np.mean(values, axis=0), "events": len(values)})
    return summary(out, hypothesis=True) | {"events": sum(r["events"] for r in out)}


def covered(r, a):
    # Allow boundary uncertainty up to 250 ms but require the endpoint itself.
    reach = a
    for s, t in sorted(r["active"] + r["inactive"]):
        if s > reach + 0.25001:
            break
        reach = max(reach, t)
    return reach >= a + 2.25 - 1e-7


def first(g, restrict="all"):
    out = []
    for r in g:
        if r["kind"] != "D" or r["missing"]:
            continue
        yes, no = [], []
        for a, b in r["active"]:
            if b - a < 0.55 - 1e-7 or any(
                a - 1 <= t < a + 0.75 - 1e-7 for t in r["contacts"]
            ):
                continue
            if restrict == "visible" and not covered(r, a):
                continue
            if restrict == "long" and b - a < 2.25 - 1e-7:
                continue
            j = np.searchsorted(r["t"], a - 1e-7)
            if j >= len(r["t"]) or r["t"][j] > a + 0.10 + 1e-7:
                continue
            assert r["t"][j] + SPAN <= b + 1e-7
            pos = any(a + 0.75 - 1e-7 <= t <= a + 2.25 + 1e-7 for t in r["contacts"])
            (yes if pos else no).append(r["s"][j])
        if yes and no:
            out.append(
                r
                | {
                    "values": compare(np.array(yes), np.array(no)),
                    "yes": len(yes),
                    "no_contact": len(no),
                }
            )
    return summary(out, hypothesis=True) | {
        k: sum(r[k] for r in out) for k in ("yes", "no_contact")
    }


def analyze(g):
    out = {
        "pre": changes(g),
        "starts": first(g),
        "post": changes(g, after=True),
        "pre_display": changes(g, inside=True),
        "pre_C": changes(g, kind="C"),
        "visible": first(g, "visible"),
        "long": first(g, "long"),
    }
    p = holm([out[k].get("new", {}).get("p", 1) for k in ["pre", "starts"]])
    for k, v in zip(["pre", "starts"], p, strict=True):
        if "new" in out[k]:
            out[k]["new"]["p_holm"] = v
    return out
