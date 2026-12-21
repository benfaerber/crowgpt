"""Select an acoustic event per file and aggregate timing by recordist."""

from collections import Counter

import numpy as np
from archive import metrics, qualified, stats, strong, tone


def selected(rows, quality=strong):
    out = []
    for r in rows:
        q = next((t for t in r["trains"] if quality(t) and t["n"] >= 10), None)
        if q is not None:
            out.append(
                {k: v for k, v in r.items() if k != "trains"}
                | {"train": q, "tempo": metrics(2 * np.array(q["pulses"]))}
            )
    return out


def stats_set(g, full=True):
    out = {"n": len(g), "contributors": len({r["who"] for r in g})}
    if not g:
        return out
    out["slowing"] = stats(
        [(r["who"], r["tempo"]["last"], r["tempo"]["first"]) for r in g]
    )
    out["rate_ms"] = np.percentile(
        [r["train"]["rate_ms"] for r in g], [10, 50, 90]
    ).tolist()
    out["calls"] = np.percentile([r["train"]["n"] for r in g], [10, 50, 90]).tolist()
    if full:
        paired = [
            (r["who"], r["train"])
            for r in g
            if r["train"]["after"] and r["train"]["before"]
        ]
        out["score"] = stats(
            [(k, t["after"]["fall"], t["before"]["fall"]) for k, t in paired]
        )
        out["tone"] = stats(
            [(k, tone(t["after"]), tone(t["before"])) for k, t in paired]
        )
        out["after_count"] = sum(tone(t["after"]) for k, t in paired)
        out["before_count"] = sum(tone(t["before"]) for k, t in paired)
        out["click"] = stats(
            [
                (k, t["clicks"][0] is not None, t["clicks"][1] is not None)
                for k, t in paired
                if "clicks" in t
            ]
        )
    return out


def study(d):
    high = selected(d)
    out = {
        "total": len(d),
        "seconds": sum(r["duration"] for r in d),
        "primary": stats_set(high),
        "species_files": dict(Counter(r["species"] for r in d)),
    }
    out["species"] = {
        sp: stats_set([r for r in high if r["species"] == sp])
        for sp in sorted({r["species"] for r in high})
    }
    for label, choose in [
        ("all", lambda r: True),
        ("american", lambda r: r["species"] == "american-crow"),
        ("other", lambda r: r["species"] != "american-crow"),
    ]:
        g = [r for r in high if choose(r)]
        for key, pred in [
            ("half0", lambda r: r["half"] == 0),
            ("half1", lambda r: r["half"] == 1),
            ("new", lambda r: not r["seen_person"]),
            ("detected", lambda r: r["train"]["prob"] >= 0.3),
            ("confident", lambda r: r["train"]["prob"] >= 0.7),
            ("near66", lambda r: 58 <= r["train"]["rate_ms"] <= 74),
        ]:
            out[label + "_" + key] = stats_set([r for r in g if pred(r)], False)
    out["narrow"] = stats_set(
        selected(d, lambda t: strong(t) and t["strength"] >= 30 and t["n"] >= 13), False
    )
    out["wide"] = stats_set(selected(d, qualified), False)
    out["weak"] = stats_set(selected(d, lambda t: qualified(t, True)), False)
    return out
