"""Compare stereo event streams at identical elapsed times since an onset."""

import json
from collections import defaultdict

import numpy as np
from catalog import OUT

KEYS = ["continued", "on_beat", "late", "early", "wait_ms", "near_entry"]


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def sequences(r, quality=-3.5, coverage=0.3):
    for s in r["streams"]:
        events = []
        for a, b, p, l, q in s["spans"]:
            if q < quality or not 11 <= b - a <= 78:
                continue
            if not any(
                x * 100 <= p < y * 100 and prob >= coverage for x, y, prob in r["det"]
            ):
                continue
            events.append((a, l))
        yield events


def prefixes(events, other, end, margin=10):
    """Define original ordinal, forecast and entry separately from outcome."""
    k = 1
    bc = 0
    for i in range(1, len(events)):
        a = events[i][0]
        last = events[i - 1][0]
        step = a - last
        if not 30 <= step <= 110:
            k = 1
            continue
        k += 1
        if last < 50 or end < a + 120:
            continue
        while bc < len(other) and other[bc] < last - 50:
            bc += 1
        entry = other[bc] - a if bc < len(other) else end + 500
        if entry < margin:
            continue
        wait = events[i + 1][0] - a if i + 1 < len(events) else end + 500
        yield {
            "a": a,
            "pace": step,
            "level": events[i][1],
            "k": min(k, 4),
            "ordinal": k,
            "entry": entry,
            "wait": wait,
        }


def outcome(r, e):
    w = r["wait"]
    error = w - r["pace"]
    return np.array(
        [
            w <= 120,
            abs(error) <= 10,
            w <= 120 and error > 10,
            error < -10,
            10 * min(w, 120),
            w <= e + 6,
        ],
        float,
    )


def contrasts(
    r,
    signals,
    margin=10,
    pace=15,
    level=6,
    cross=False,
    rng=None,
    ordinal=True,
    quiet=False,
):
    for side in [0, 1]:
        a = signals[side]
        b = [t for t, _ in signals[1 - side]]
        if len(a) < 2 or not b:
            continue
        if rng is not None:
            shift = rng.integers(300, r["end"] - 299)
            b = sorted(int((t + shift) % r["end"]) for t in b)
        g = list(prefixes(a, b, r["end"], margin))
        ref = g
        if cross:
            ref = list(prefixes(signals[1 - side], [t for t, _ in a], r["end"], margin))
        for q in g:
            e = q["entry"]
            if not e <= q["pace"] - margin or e >= q["wait"]:
                continue
            match = [
                s
                for s in ref
                if abs(s["a"] - q["a"]) >= 240
                and (q["k"] == s["k"] or not ordinal)
                and abs(s["level"] - q["level"]) <= level
                and abs(s["pace"] - q["pace"]) <= pace
                and e <= s["pace"] - margin
                and e < s["wait"]
                and (120 if quiet else e) < s["entry"]
            ]
            yield {
                "id": r["id"],
                "who": r["who"],
                "species": r["species"],
                "side": side,
                "q": q,
                "refs": match,
            }


def sample(data, quality=-3.5, coverage=0.3):
    return [(r, list(sequences(r, quality, coverage))) for r in data]


def compare(sample, **kwargs):
    return [item for r, s in sample for item in contrasts(r, s, **kwargs)]


def paired(r):
    q = r["q"]
    e = q["entry"]
    return np.stack(
        [outcome(q, e), np.mean([outcome(s, e) for s in r["refs"]], axis=0)]
    )


def groups(matches, f=paired):
    files = defaultdict(lambda: defaultdict(list))
    for m in matches:
        if m["refs"]:
            x = f(m)
            if x is not None:
                files[m["who"]][m["id"]].append(x)
    return {
        k: np.mean([np.mean(v, 0) for v in g.values()], 0) for k, g in files.items()
    }


def estimates(x, keys=KEYS):
    if not len(x):
        return {}
    a = np.stack(list(x.values()))
    w = np.random.default_rng(197).exponential(size=(5000, len(a)))
    boot = (w @ (a[:, 0] - a[:, 1])) / w.sum(1, keepdims=True)
    ci = np.quantile(boot, [0.025, 0.975], 0)
    return {
        k: {"entry": s, "control": t, "diff": [s - t, l, h]}
        for k, s, t, l, h in zip(keys, *a.mean(0), *ci)
    }


def summary(allcases):
    g = [r for r in allcases if r["refs"]]
    x = groups(g)
    out = {
        "eligible": len(allcases),
        "matched": len(g),
        "files": len({r["id"] for r in g}),
        "contributors": len(x),
        "outcomes": estimates(x),
    }
    if not g:
        return out

    def timing(r):
        def z(s):
            return np.array([10 * (s["wait"] - s["pace"])])

        controls = [z(s) for s in r["refs"] if s["wait"] <= 120]
        if controls and r["q"]["wait"] <= 120:
            return np.stack([z(r["q"]), np.mean(controls, 0)])

    y = groups(g, timing)
    out["both_continue"] = {"contributors": len(y), "stats": estimates(y, ["error_ms"])}
    d = np.stack(list(x.values()))
    z = (d[:, 0] - d[:, 1])[:, 0]
    out.update(fewer=int(sum(z < 0)), more=int(sum(z > 0)), ties=int(sum(z == 0)))
    return out


def show(label, s):
    print(
        label,
        s["eligible"],
        s["matched"],
        s["files"],
        s["contributors"],
        {
            k: np.round(v["diff"], 3).tolist()
            for k, v in s["outcomes"].items()
            if k in ["continued", "on_beat", "wait_ms"]
        },
        flush=True,
    )


def analysis(rows, tag, variants=True):
    data = sample(rows)
    raw = compare(data)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / f"matches-{tag}.json").write_text(json.dumps(raw))
    out = {"main": summary(raw)}
    if variants:
        for key, opt in [
            ("opposite", {"cross": True}),
            ("strict_pace", {"pace": 8}),
            ("any_position", {"ordinal": False}),
            ("quiet", {"quiet": True}),
            ("margin", {"margin": 15}),
        ]:
            out[key] = summary(compare(data, **opt))
        for key, opt in [
            ("strict", {"quality": -2}),
            ("wide", {"quality": -5}),
            ("strong", {"coverage": 0.5}),
        ]:
            out[key] = summary(compare(sample(rows, **opt)))
    for key, v in out.items():
        show(tag + " " + key, v)
    return out
