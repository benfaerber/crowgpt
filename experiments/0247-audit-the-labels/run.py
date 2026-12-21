"""Audit decoding and timing, then vary age and other matching requirements."""

import sqlite3
import sys
from collections import Counter

import numpy as np
from decode_check import DATA, HERE, SHIFTS, cached, data
from sklearn.preprocessing import normalize

sys.path.insert(0, str(HERE.parent / "0245-second-gesture-model"))
from twodecks import decks, display_model

# isort: split
from marked import save
from transfer_eval import score, within


def duplicates(g):
    # Zero-lag cross-recording screen, then restrict to retained calls.
    w = np.stack([r["wave"] for r in g])
    a = normalize(w - w.mean(1, keepdims=True))
    hits = []
    for i in range(0, len(g), 200):
        x, y = np.where(abs(a[i : i + 200] @ a.T) > 0.95)
        hits.extend(
            (i + j, k)
            for j, k in zip(x, y, strict=True)
            if i + j < k and g[i + j]["id"] != g[k]["id"]
        )
    return {
        "pairs": len(hits),
        "recordings": len({g[v]["id"] for p in hits for v in p}),
        "beg": sum(g[i]["beg"] or g[j]["beg"] for i, j in hits),
        "different_recordists": sum(g[i]["rec"] != g[j]["rec"] for i, j in hits),
        "mixed": sum(g[i]["mixed"] or g[j]["mixed"] for i, j in hits),
    }


def stats(g, names):
    out = {}
    for k, h, blocks in [
        ("file", g, ["rec", "id"]),
        ("file_age", g, ["rec", "id", "age"]),
        ("file_age_count", g, ["rec", "id", "age", "number"]),
        ("recordist", g, ["rec"]),
        ("recordist_age", g, ["rec", "age"]),
        ("recordist_age_count", g, ["rec", "age", "number"]),
        ("recordist_month", [r for r in g if r["month"]], ["rec", "month"]),
        ("recordist_age_month", [r for r in g if r["month"]], ["rec", "age", "month"]),
        (
            "unambiguous",
            [r for r in g if not (r["beg"] and r["overlap"])],
            ["rec", "id"],
        ),
        (
            "one_no_overlap",
            [r for r in g if r["number"] == 1 and not (r["beg"] and r["overlap"])],
            ["rec", "id"],
        ),
        ("age1_file", [r for r in g if r["age"] == 1], ["rec", "id"]),
        ("age2_file", [r for r in g if r["age"] == 2], ["rec", "id"]),
    ]:
        out[k] = within(h, names, blocks)
    return out


def shifts(g, names, models, q):
    valid = [
        r
        for r in g
        if r["mixed"] and all(r["start"] + s in q[r["id"]][0] for s in SHIFTS)
    ]
    out = {}
    for s in SHIFTS:
        z = [r | q[r["id"]][0][r["start"] + s] for r in valid]
        z = score(z, models)
        out[str(s)] = within(z, names, ["rec", "id"])
    return out


def main():
    raw, _ = data()
    q = cached()
    g = []
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    dates = dict(db.execute("select id,date from recordings"))
    db.close()
    for r in raw:
        a, b = q[r["id"]]
        if r["start"] not in a:
            continue
        z = a[r["start"]]
        m = bool(b)
        date = dates.get(r["id"]) or ""
        flags = r["flags"]
        overlap = any(
            flags.get(k, False)
            for k in ["alert", "mob", "softSong", "rattle", "scold", "grief"]
        )
        g.append(
            r
            | z
            | {
                "mixed": m,
                "old": r["x"],
                "month": date[5:7] if len(date) >= 7 else "",
                "age": flags["crowAge"],
                "number": flags["crowCount"],
                "overlap": overlap,
            }
        )
    h = [v for v in g if v["mixed"]]
    alt = [r | q[r["id"]][1][r["start"]] for r in h if r["start"] in q[r["id"]][1]]
    check = {
        "sample": len(raw),
        "compared": len(g),
        "exact": sum(r["exact"] for r in g),
        "changed_time": sum(r.get("pos_diff", 0) != 0 for r in g),
        "lowest_cosine": min(r.get("sim", 1) for r in g),
        "seek_reproduced": sum(r.get("seek_reproduced", True) for r in g),
        "mixed": len(h),
        "mixed_exact": sum(r["exact"] for r in h),
        "alternative": len(alt),
        "min_alternative_cosine": min(r["sim"] for r in alt),
        "duplicates": duplicates(g),
    }
    models = dict(zip(("first", "second"), map(display_model, decks()), strict=True))
    names = [*models, "level", "age"]
    calls = score([r for r in g if r["crow"]], models)
    out = {
        "integrity": check,
        "cells": dict(
            Counter(f"{r['age']}_{'beg' if r['beg'] else 'other'}" for r in calls)
        ),
        "beg_other_flag": sum(r["beg"] and r["overlap"] for r in calls),
        "checks": stats(calls, names),
        "alternative": within(
            score([r for r in alt if r["crow"]], models), names, ["rec", "id"]
        ),
        "shifts": shifts(calls, names, models, q),
    }
    save(HERE / "results.json", out)
    print(check)
    for z in [out["checks"], out["shifts"]]:
        for k, v in z.items():
            print(
                k,
                v["groups"],
                *[round(x["rank"], 3) for x in v.get("models", {}).values()],
            )


if __name__ == "__main__":
    main()
