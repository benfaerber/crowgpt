"""Test the isolated high-frequency pulse and order of the three acoustic parts."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks, peak_widths

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0215-finding-the-suffix"))
from paired import primary, save, stats, tone
from pulse import F, pulse_envelope

OUT = F.DATA / "experiments" / HERE.name


def contrasts(rows, key):
    g = [r for r in rows if r["paired"]]
    return {
        "total": len(rows),
        "after": sum(r["after"][key] for r in rows if r["available"]),
        "available": sum(r["available"] for r in rows),
        "positives": sum(r["after"][key] for r in g),
        "negatives": sum(r["before"][key] for r in g),
        "test": stats([(r["date"], r["after"][key], r["before"][key]) for r in g]),
    }


def clicks(env, t, sign):
    ref = t["last"] if sign == 1 else t["first"]
    p, d = find_peaks(
        env, distance=18, prominence=10, height=(t["level"] - 20, t["level"] + 10)
    )
    widths = peak_widths(env, p, rel_height=0.5)[0]
    candidates = [
        {
            "gap": 2 * int((x - ref) * sign),
            "relative": float(height - t["level"]),
            "width": 2 * w,
            "prom": float(v),
        }
        for x, height, w, v in zip(p, d["peak_heights"], widths, d["prominences"])
        if 80 <= (x - ref) * sign <= 150 and w <= 19
    ]
    return max(candidates, key=lambda z: z["prom"]) if candidates else None


def analyze(r, src):
    g = r["train"]
    y = F.load(src)
    e = pulse_envelope(y)
    v = {k: r[k] for k in ["id", "date", "coo", "click", "lc", "mave", "half"]}
    v["available"] = len(e) - g["last"] >= 175
    v["paired"] = v["available"] and g["first"] >= 175
    for key, sign in [("after", 1), ("before", -1)]:
        m = clicks(e, g, sign)
        low = tone(g[key])
        # Matched mirrored windows. Inside each use the falling-tone score.
        v[key] = {
            "coo": low,
            "click": m is not None,
            "ordered": bool(low and m),
            "features": m,
        }
    return v


def stats_all(rows):
    out = {k: contrasts(rows, k) for k in ["click", "ordered", "coo"]}
    out["onset_order"] = {
        "tone_only": sum(
            v["after"]["coo"] and not v["after"]["click"]
            for v in rows
            if v["available"]
        ),
        "click_only": sum(
            v["after"]["click"] and not v["after"]["coo"]
            for v in rows
            if v["available"]
        ),
    }
    f = [r["after"]["features"] for r in rows if r["available"] and r["after"]["click"]]
    if f:
        out["acoustic"] = {
            k: np.percentile([m[k] for m in f], [10, 50, 90]).tolist() for k in f[0]
        }
    return out


def holm(ps):
    p = np.array(ps)
    order = np.argsort(p)
    n = len(p)
    corrected = np.ones(n)
    corrected[order] = np.minimum(
        1, np.maximum.accumulate(p[order] * np.arange(n, 0, -1))
    )
    return corrected.tolist()


def main():
    src = {r["id"]: r for r in F.corpus()}
    OUT.mkdir(exist_ok=True, parents=True)
    out = {}
    for half in [0, 1]:
        g = [analyze(r, src[r["id"]]) for r in primary(half) if r["train"]]
        save(OUT / f"part{half}.json", g)
        re = out[str(half)] = {}
        for key, rows in [
            ("all", g),
            ("mentioned", [r for r in g if r["click"]]),
            ("unmarked", [r for r in g if not r["click"]]),
            ("lc", [r for r in g if r["lc"]]),
            ("mave", [r for r in g if r["mave"]]),
            ("other", [r for r in g if not r["lc"]]),
        ]:
            a = re[key] = stats_all(rows)
            print(
                half,
                key,
                len(rows),
                [
                    (
                        v["test"]["n"],
                        v["positives"],
                        v["negatives"],
                        v["test"].get("tail"),
                    )
                    for v in [a["click"], a["ordered"]]
                ],
            )
        print(re["all"]["onset_order"], re["all"].get("acoustic"))
    p = []
    for directory, tag in [
        ("0215-finding-the-suffix", "main"),
        ("0216-fast-clock", "peak"),
    ]:
        p.append(
            json.loads((HERE.parent / directory / "results.json").read_text())["1"][
                tag
            ]["primary"]["tail"]
        )
    p.append(out["1"]["all"]["click"]["test"]["tail"])
    out["family"] = {
        "tests": ["falling_after", "slowing", "click_after"],
        "raw": p,
        "holm": holm(p),
    }
    print(out["family"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
