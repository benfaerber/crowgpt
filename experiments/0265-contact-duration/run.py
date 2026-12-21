"""Does alignment to visible withdrawal add to alignment to contact?"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0253-when-the-call-ends"))
from profiles import FIELDS, annotations, by, paired_stats, save, summaries

# isort: split
from touch import read

KEEP = ["level", "strong", "regular", "middle", "reviewed", "mix", "pitch_power"]
I = [FIELDS.index(k) for k in KEEP]


def complete(g):
    source = by([v for v in read() if v["grade"] == "I"], "seq")
    out = []
    for r in g:
        for v in r["touch"]:
            if v["grade"] != "I":
                continue
            a, b = v["on"], v["off"]
            seq = [x for i in v["seqs"] for x in source[i]]
            assert any(abs(x["on"] - a) < 1e-6 for x in seq)
            assert any(abs(x["off"] - b) < 1e-6 for x in seq)
            left = not any(
                abs(x["on"] - a) < 1e-6 and x["on"] > x["a"] + 0.05 for x in seq
            )
            right = not any(
                abs(x["off"] - b) < 1e-6 and x["off"] < x["a"] + x["n"] / 8 - 0.05
                for x in seq
            )
            gap = min(
                [max(a - u["off"], u["on"] - b) for u in r["touch"] if u is not v]
                + [99]
            )
            active = any(u <= a - 0.35 and w >= b + 0.35 for u, w in r["active"])
            out.append(
                {
                    "r": r,
                    "key": r["key"],
                    "uploader": r["uploader"],
                    "deck": r["deck"],
                    "a": a,
                    "b": b,
                    "duration": b - a,
                    "left": left,
                    "right": right,
                    "gap": gap,
                    "active": active,
                    "item": v["item"],
                }
            )
    return out


def delta(q, at, extent=0.35):
    l = summaries(q["r"], at, -extent, -0.05)
    u = summaries(q["r"], at, 0.05, extent)
    if l is None or u is None:
        return None
    return u[I] - l[I]


def report(g, keys, ci=True):
    h = by(g, "uploader")
    z = {"events": len(g), "files": len(by(g, "key")), "uploaders": len(h)}
    for key in keys:
        if not h:
            continue
        y = np.stack(
            [
                np.mean(
                    [np.mean([q[key] for q in w], 0) for w in by(v, "key").values()], 0
                )
                for v in h.values()
            ]
        )
        z[key] = {
            k: paired_stats(a, False) if ci else a.mean()
            for k, a in zip(KEEP, y.T, strict=True)
        }
    return z


def align(rows, extent=0.35):
    h = []
    for q in rows:
        on = delta(q, q["a"], extent)
        off = delta(q, q["b"], extent)
        if on is None or off is None:
            continue
        h.append(q | {"on": on, "off": off, "change": 0.5 * (on - off)})
    return report(h, ["on", "off", "change"])


def alternate(rows, field="key", diff=0.20, fixed=None, extent=0.35):
    samples = []
    for r in rows:
        d = delta(r, r["b"], extent)
        if d is None:
            continue
        if fixed:
            durations = [fixed] if abs(r["duration"] - fixed) >= diff - 1e-6 else []
        else:
            durations = [
                s["duration"]
                for s in rows
                if s is not r
                and (field is None or s[field] == r[field])
                and abs(s["duration"] - r["duration"]) >= diff - 1e-6
            ]
        v = [x for t in durations if (x := delta(r, r["a"] + t, extent)) is not None]
        if v:
            samples.append(
                r
                | {
                    "actual": -d,
                    "fake": -np.mean(v, 0),
                    "extra": np.mean(v, 0) - d,
                    "n": len(v),
                }
            )
    return report(samples, ["actual", "fake", "extra"]) | {
        "comparisons": sum(r["n"] for r in samples)
    }


def curve(rows, anchor):
    out = {}
    for i in range(-14, 15):
        v = []
        for q in rows:
            z = summaries(q["r"], q[anchor], i * 0.1 - 0.05, i * 0.1 + 0.05)
            if z is not None:
                v.append(q | {"x": z[I]})
        out[str(i)] = report(v, ["x"], False)
    return out


def analyze(g):
    v = [r for r in g if not (r["left"] or r["right"])]
    h = [r for r in v if delta(r, r["a"]) is not None and delta(r, r["b"]) is not None]
    z = {
        "total": len(g),
        "cut_left": sum(r["left"] for r in g),
        "cut_right": sum(r["right"] for r in g),
        "uncensored": len(v),
        "all": align(g),
        "edges": align(h),
        "active": align([r for r in h if r["active"]]),
        "items": align([r for r in h if r["item"]]),
        "isolated": align([r for r in h if r["gap"] > 0.35]),
        "within_clip": alternate(h),
        "within_uploader": alternate(h, "uploader"),
        "all_other": alternate(h, None),
        "same_video_half_second": alternate(h, diff=0.5),
        "same_video_short": alternate(h, extent=0.22),
        "all_short": alternate(h, None, extent=0.22),
        "fixed": {str(i): alternate(h, fixed=i) for i in (0.5, 0.75, 1.0, 1.25)},
        "length_groups": {},
        "sets": {k: align(x) for k, x in by(h, "deck").items()},
    }
    for name, r in [
        ("short", [r for r in h if r["duration"] <= 0.75001]),
        ("long", [r for r in h if r["duration"] > 0.75001]),
        ("both", h),
    ]:
        z["length_groups"][name] = {
            "aligned": align(r),
            "on": curve(r, "a"),
            "off": curve(r, "b"),
        }
    return z


def main():
    g = complete(annotations())
    z = analyze(g)
    a = z["edges"]
    print(
        len(g),
        z["uncensored"],
        a["events"],
        a["uploaders"],
        a["on"]["level"],
        a["off"]["level"],
    )
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
