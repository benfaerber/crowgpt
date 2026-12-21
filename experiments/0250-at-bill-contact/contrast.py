"""Within-clip estimates on silent intervals, then aggregate by uploader."""

import sys

import numpy as np
from episodes import OUT, Run, cached
from touch import by
from warble import all_scores

# isort: split
from paired import paired_stats
from voice_transfer import hand_models


def sounds(k):
    g = cached(k)
    m = hand_models()
    from replicate import AUDIO
    from windows import OUT as FIRST

    path = FIRST if k == 1 else AUDIO
    out = []
    with Run(f"0250 modulation {k}", ["measure"]).stage("measure") as stage:
        for j, r in enumerate(g, 1):
            dest = OUT / f"mod{k}-{r['no']:03}.npz"
            if not dest.is_file():
                s = all_scores(r["wave"])
                tmp = dest.with_suffix(".new.npz")
                np.savez(tmp, **s)
                tmp.replace(dest)
            s = dict(np.load(dest))
            t = s.pop("time")
            x = np.load(path / f"{r['key']}.npz")["feat"]
            for key, model in m.items():
                s[key] = np.interp(t, r["t"] + 0.225, model.decision_function(x))
            s["db450"] = np.interp(t, r["t"] + 0.225, r["s"][:, -1])
            assert np.isfinite(np.stack(list(s.values()))).all()
            out.append(r | {"measure": s, "clock": t + r["dt"]})
            stage.update(j, len(g))
    return out


def inside(t, intervals, pad=0.0):
    keep = np.zeros(len(t), bool)
    for a, b in intervals:
        keep |= (t >= a + pad - 1e-6) & (t <= b - pad + 1e-6)
    return keep


def groups(
    g, grades="I", pad=0, guard=0.32, shift=0, mode="all", restrict=None, coarse=False
):
    h = []
    for r in g:
        t = r["clock"] - shift
        active = inside(t, r["active"], pad)
        touch = r["touch"]
        if restrict == "clean" and (
            abs(r["duration_error"]) > 0.25 or abs(r["dt"]) > 0.1 or r["has_slow"]
        ):
            continue
        if coarse:
            v = [(s - 0.10, s + 0.50) for s in r["contacts"]]
            blocked = v
        else:
            v = [
                (z["on"], z["off"])
                for z in touch
                if z["grade"] in grades and (restrict != "item" or z["item"])
            ]
            blocked = [(z["on"], z["off"]) for z in touch]
        if not v:
            continue
        if mode == "early":
            v = [(a, min(a + 0.40, b)) for a, b in v]
        elif mode == "late":
            v = [(max(a, b - 0.40), b) for a, b in v]
        elif mode == "middle":
            v = [(a + 0.125, b - 0.125) for a, b in v]
        elif mode == "same":
            active = inside(
                t,
                [(a, b) for a, b in r["active"] if any(s < b and e > a for s, e in v)],
                pad,
            )
        j = active & ~inside(t, blocked, -guard)
        i = active & inside(t, v)
        assert not (j & i).any()
        if mode == "before":
            j &= inside(t, [(a - 1.5, a) for a, _ in v])
        if mode == "after":
            j &= inside(t, [(b, b + 1.5) for _, b in v])
        if i.sum() >= 3 and j.sum() >= 3:
            h.append(
                r
                | {
                    "i": np.flatnonzero(i),
                    "j": np.flatnonzero(j),
                    "events": sum(any(i & inside(t, [s])) for s in v),
                }
            )
    return h


def estimates(h, fields=None, match=None, caliper=1.0, min_span=2):
    out = []
    for r in h:
        i, j = r["i"], r["j"]
        a, b = np.meshgrid(i, j, indexing="ij")
        a, b = a.ravel(), b.ravel()
        if match is not None:
            for key, cal in [(match, caliper)] if isinstance(match, str) else match:
                y = r["measure"][key]
                keep = abs(y[a] - y[b]) <= cal
                a, b = a[keep], b[keep]
            if min(len(np.unique(a)), len(np.unique(b))) < min_span:
                continue
        v = {}
        for key in fields or r["measure"]:
            x = r["measure"][key]
            y = x[a] - x[b]
            v[key] = [x[a].mean(), x[b].mean(), y.mean(), 0.5 + 0.5 * np.sign(y).mean()]
        out.append(
            {
                "uploader": r["uploader"],
                "no": r["no"],
                "events": r["events"],
                "pos": len(np.unique(a)),
                "neg": len(np.unique(b)),
                "pairs": len(a),
                "z": v,
            }
        )
    return out


def average(rows):
    if not rows:
        return {}
    return {
        name: np.stack(
            [
                np.mean([r["z"][name] for r in v], 0)
                for v in by(rows, "uploader").values()
            ]
        )
        for name in rows[0]["z"]
    }


def describe(g, **kwargs):
    h = groups(g, **kwargs)
    x = estimates(h)
    a = average(x)
    print("clips", len(x), "groups", len(by(x, "uploader")))
    for k, v in sorted(a.items(), key=lambda z: z[1][:, 3].mean(), reverse=True):
        q = v[:, 3]
        print(
            f"{k:18} {v[:, 0].mean():9.4f} {v[:, 1].mean():9.4f} {q.mean():.3f} {sum(q > 0.5):2} {np.median(q):.3f}"
        )
    for r in x:
        print(
            r["no"],
            r["events"],
            r["pos"],
            r["neg"],
            *[
                f"{r['z'][k][3]:5.2f}"
                for k in [
                    "level",
                    "reviewed",
                    "detail_ratio",
                    "vibrato_power",
                    "treble",
                    "sustain",
                ]
            ],
        )


def metrics(x, hypothesis=False):
    a = average(x)
    out = {"clips": len(x), "groups": len(by(x, "uploader"))}
    if a:
        out.update({k: sum(r[k] for r in x) for k in ("events", "pos", "neg", "pairs")})
        for k, v in a.items():
            out[k] = {
                "means": v[:, :2].mean(0),
                "rank": v[:, 3].mean(),
                "over_half": paired_stats(v[:, 3] - 0.5, hypothesis),
                "difference": paired_stats(v[:, 2], False),
            }
    return out


if __name__ == "__main__":
    describe(sounds(int(sys.argv[1])))
