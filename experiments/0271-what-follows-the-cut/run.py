"""Look beyond an excerpt on a time axis recovered from its original."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0268-recover-wild-audio"))
from boundaries import HZ, SR, Run, envelope
from link import ARCHIVE, DATA, by, counts, save
from marked import read

OUT = DATA / "experiments" / HERE.name
THRESHOLDS = (6, 10, 14)


def spectrum(y, a, b):
    lo = round(SR * a)
    hi = round(SR * b)
    assert 0 <= lo < hi <= len(y)
    frames = np.lib.stride_tricks.sliding_window_view(y[lo:hi], 400)[::160]
    p = np.abs(np.fft.rfft(frames * np.hanning(400), n=800)) ** 2
    h = p[:, 20:250].mean(axis=0).reshape(46, 5).sum(axis=1) + 1e-20
    return np.sqrt(h / h.sum())


def detect(y, db, ref, level, start):
    lo = round(HZ * (start + 0.1))
    hi = round(HZ * (start + 1.2))
    mask = db[lo:hi] >= level
    onoff = np.diff(np.r_[0, mask, 0].astype(int))
    out = []
    for u, v in zip(
        np.flatnonzero(onoff == 1), np.flatnonzero(onoff == -1), strict=True
    ):
        if v - u < 20:
            continue
        a = (lo + u) / HZ
        b = (lo + v) / HZ
        out.append({"on": a, "off": b, "similarity": spectrum(y, a, b) @ ref})
    return out


def analyze(f, peers, y, db):
    v = f["events"]
    third = v[2]["full_off"]
    end = v[0]["n"] == 3
    spans = [(x["full_on"], x["full_off"]) for x in v[:3]]
    level = np.median(
        [
            np.median(
                db[round((0.8 * a + 0.2 * b) * HZ) : round((0.2 * a + 0.8 * b) * HZ)]
            )
            for a, b in spans
        ]
    )
    vec = np.mean([spectrum(y, a, b) for a, b in spans], axis=0)
    vec /= np.linalg.norm(vec)
    z = {k: f[k] for k in ["file", "who", "ref", "strict", "group"]}
    covered = third + 1.2 <= len(y) / SR
    z.update(end=end, covered=covered, remaining=len(y) / SR - third)
    if not covered:
        return z
    other = [
        q["full_on"] - third
        for g in peers
        for q in g["events"]
        if q["seq"] != v[2]["seq"] and 0 <= q["full_on"] - third < 1.2
    ]
    z["additional_export"] = bool(other)
    for k in THRESHOLDS:
        events = detect(y, db, vec, level - k, third)
        overlap = [
            w
            for w in events
            if not end
            and min(v[3]["full_off"], w["off"]) - max(v[3]["full_on"], w["on"])
            >= 0.07999
        ]
        z[str(k)] = {
            "activity": bool(events),
            "similar": any(w["similarity"] >= 0.85 for w in events),
            "fourth_overlap": bool(overlap),
            "fourth_similar": any(w["similarity"] >= 0.85 for w in overlap),
            "events": events,
        }
    return z


def check(item):
    ref, peers = item
    rows = [f for f in peers if f["events"][0]["n"] >= 3]
    if not rows:
        return []
    y = read({"path": ARCHIVE / (ref + ".mp3")}, SR)
    db = uniform_filter1d(envelope(ref)[1], 7, mode="nearest")
    return [analyze(f, peers, y, db) for f in rows]


def rate(rows, k, key):
    a = [np.mean([x[k][key] for x in g]) for g in by(rows, "who").values()]
    return {
        "positive": sum(x[k][key] for x in rows),
        "fraction": np.mean(a),
        "interval": np.percentile(
            np.random.default_rng(271).choice(a, (20000, len(a))).mean(1), [2.5, 97.5]
        ),
    }


def group(rows, end):
    full = [x for x in rows if x["covered"]]
    z = {
        "candidates": len(rows),
        "covered": len(full),
        "contributors": len(by(full, "who")),
        "originals": len(by(full, "ref")),
        "additional_export": sum(x["additional_export"] for x in full),
    }
    for k in THRESHOLDS:
        keys = ["activity", "similar"]
        if not end:
            keys += ["fourth_overlap", "fourth_similar"]
        z[str(k)] = {key: rate(full, str(k), key) for key in keys}
    return z


def paired(rows, key):
    v = []
    for g in by([x for x in rows if x["covered"]], "ref").values():
        h = by(g, "end")
        if len(h) < 2:
            continue
        v.append(
            {
                "who": g[0]["who"],
                "delta": np.mean([x["10"][key] for x in h[False]])
                - np.mean([x["10"][key] for x in h[True]]),
            }
        )
    d = [np.mean([x["delta"] for x in g]) for g in by(v, "who").values()]
    return {
        "originals": len(v),
        "contributors": len(d),
        "difference": np.mean(d) if d else None,
    }


def report(rows):
    return {
        "end": group([v for v in rows if v["end"]], True),
        "continues": group([v for v in rows if not v["end"]], False),
        "paired": {k: paired(rows, k) for k in ["activity", "similar"]},
    }


def run():
    audited = json.loads(
        (OUT.with_name("0270-check-clock-alternatives") / "audited.json").read_text()
    )
    forecasts = json.loads(
        (OUT.with_name("0269-listen-to-the-third") / "forecasts.json").read_text()
    )
    target = {f["file"]: f for f in forecasts}
    eligible = [f for f in audited if f["usable"]]
    groups = by(eligible, "ref")
    out = []
    with (
        Run("0271 Checking cut boundaries", ["read"]).stage("read") as st,
        ProcessPoolExecutor(5) as pool,
    ):
        for i, v in enumerate(pool.map(check, groups.items()), 1):
            out += v
            st.update(i, len(groups))
    test = [v for v in out if v["file"] in target and v["strict"]]
    assert all(target[r["file"]]["end"] == r["end"] for r in test)
    z = {"input": counts(eligible), "primary": report(test), "expanded": report(out)}
    save(OUT / "tails.json", out)
    save(HERE / "results.json", z)
    for k in ["primary", "expanded"]:
        for item in ["end", "continues"]:
            d = z[k][item]
            print(k, item, d["candidates"], d["covered"], d["10"], flush=True)


if __name__ == "__main__":
    run()
