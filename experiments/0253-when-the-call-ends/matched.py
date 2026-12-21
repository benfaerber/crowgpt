"""Subtract the change at an observed event from that of its local controls."""

import numpy as np
from profiles import FIELDS, by, paired_stats

BASE = {"level": 4.0, "strong": 0.20}


def matched(cases, controls, limits=None):
    h = by(controls, "key")
    if limits is None:
        limits = BASE
    out = []
    for a in cases:
        other = h.get(a["key"], [])
        v = [
            b
            for b in other
            if all(abs(a[k] - b[k]) <= eps + 1e-8 for k, eps in limits.items())
        ]
        if not v:
            continue
        # A larger result indicates a larger drop at actual contact.
        ref = np.mean([r["change"] for r in v], 0)
        out.append(
            a
            | {
                "reference": ref,
                "contrast": ref - a["change"],
                "d_level": np.mean([b["level"] for b in v]) - a["level"],
                "d_strong": np.mean([b["strong"] for b in v]) - a["strong"],
                "d_end": np.mean([b["end"] for b in v]) - a["end"],
                "controls": len(v),
            }
        )
    return out


def average(g, key):
    return np.stack(
        [
            np.mean(
                [np.mean([r[key] for r in f], axis=0) for f in by(v, "key").values()],
                axis=0,
            )
            for v in by(g, "uploader").values()
        ]
    )


def summarize(v, key="contrast", full=False, primary=False):
    a = {"events": len(v), "clips": len(by(v, "key")), "groups": len(by(v, "uploader"))}
    if not v:
        return a
    y = average(v, key)
    a["means"] = dict(zip(FIELDS, np.mean(y, 0), strict=True))
    for field in (
        ("strong", "level", "middle", "regular", "mix", "reviewed")
        if full
        else ("strong",)
    ):
        a[field] = paired_stats(
            y[:, FIELDS.index(field)], primary and field == "strong"
        )
    if key == "contrast":
        a["available_controls"] = sum(r["controls"] for r in v)
        a["balance"] = {
            k: average(v, k).mean() for k in ["d_level", "d_strong", "d_end"]
        }
        a["by_set"] = {
            k: np.mean(average(g, key), axis=0)[:4] for k, g in by(v, "deck").items()
        }
        if full:
            for k in ("pre", "post", "change", "reference"):
                a[k] = dict(zip(FIELDS, average(v, k).mean(0), strict=True))
    if primary:
        a["passes"] = bool(
            a["groups"] >= 12
            and len(a["by_set"]) == 2
            and all(v[0] > 0 for v in a["by_set"].values())
            and a["strong"]["mean"] > 0
            and a["strong"]["p"] < 0.05
        )
    return a
