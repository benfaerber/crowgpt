"""Locked score and controls for contact within an ongoing display."""

import numpy as np
from contrast import average, estimates, groups, inside, paired_stats, sounds
from touch import HERE, by, save

FIELDS = [
    "mix",
    "return",
    "pitch_ratio",
    "bands_ratio",
    "level",
    "reviewed",
    "any_crow",
    "sustain",
    "reliable",
    "voicing",
    "treble",
]


def mix(m):
    return m["return"] + m["pitch_ratio"] + m["bands_ratio"]


def extend(g):
    for r in g:
        m, t = r["measure"], r["clock"]
        m["mix"] = mix(m)
        m["prior"] = np.interp(t - 0.64, t, m["level"], left=np.nan)
        m["prior_review"] = np.interp(t - 0.64, t, m["reviewed"], left=np.nan)
        m["end"] = np.full_like(t, np.nan)
        for a, b in r["active"]:
            k = inside(t, [(a, b)])
            m["end"][k] = b - t[k]
        # Conservative within-clip floor. Can include a sustained vocalization.
        m["relative"] = m["level"] - np.percentile(m["level"], 10)
    return g


def change(h, which):
    for r in h:
        a, b = r["i"], r["j"]
        if which == "inactive":
            t = r["clock"]
            blocked = [(z["on"], z["off"]) for z in r["touch"]]
            b = np.flatnonzero(inside(t, r["inactive"]) & ~inside(t, blocked, -0.32))
        elif which == "loud":
            v = r["measure"]["relative"] >= 6
            a, b = a[v[a]], b[v[b]]
        elif which == "beg":
            v = r["measure"]["reviewed"] >= 0
            a, b = a[v[a]], b[v[b]]
        if min(len(a), len(b)) >= 3:
            assert not set(a).intersection(b)
            yield r | {"i": a, "j": b}


def report(h, match=None, test=False, detail=False):
    v = estimates(h, FIELDS, match)
    z = average(v)
    u = {"clips": len(v), "uploaders": len(by(v, "uploader"))}
    if not v:
        return u
    u["rank"] = {k: x[:, 3].mean() for k, x in z.items()}
    u["wins"] = int(np.sum(z["mix"][:, 3] > 0.5 + 1e-10))
    if detail or test:
        u["centers"] = [sum(r[k] for r in v) for k in ["pos", "neg"]]
        u["means"] = {k: x[:, :2].mean(0) for k, x in z.items()}
        u["rank_minus_half"] = paired_stats(z["mix"][:, 3] - 0.5, test)
        u["score_difference"] = paired_stats(z["mix"][:, 2], False)
        for k in ["level", "reviewed", "any_crow"]:
            u[f"rank_advantage_{k}"] = paired_stats(z["mix"][:, 3] - z[k][:, 3], False)
    return u


def analyze(g, test=False):
    h = groups(g)
    full = report(h, test=test, detail=True)
    full["events"] = sum(r["events"] for r in h)
    if test:
        full["passed"] = (
            full["uploaders"] >= 10
            and full["rank"]["mix"] > 0.5
            and full["rank_minus_half"]["p"] < 0.05
        )
    out = {"all": full}
    for mode in ["early", "late", "middle", "before", "after", "same"]:
        out[mode] = report(groups(g, mode=mode))
    for name in ["clean", "item"]:
        out[name] = report(groups(g, restrict=name))
    for name in ["T", "IT", "O"]:
        out[name] = report(groups(g, grades=name))
    out["coarse"] = report(groups(g, coarse=True))
    out["guard"] = report(groups(g, guard=0.6))
    for pad in [0.15, 0.32]:
        out[f"pad{pad}"] = report(groups(g, pad=pad))
    for key in ["inactive", "loud", "beg"]:
        out[key] = report(change(h, key), detail=True)
    level = ("level", 1)
    end = ("end", 0.3)
    for name, match in [
        ("level", [level]),
        ("reviewed", [("reviewed", 1)]),
        ("both", [level, ("reviewed", 0.75)]),
        ("end", [end]),
        ("level_end", [level, end]),
        ("prior", [("prior", 1)]),
        ("prior_review", [("prior_review", 0.75)]),
    ]:
        out["match_" + name] = report(h, match, detail=True)
    out["shift"] = {
        f"{i * 0.15:.2f}": report(groups(g, shift=i * 0.15)) for i in range(-10, 11)
    }
    return out


if __name__ == "__main__":
    out = {}
    for k in (1, 2):
        z = analyze(extend(sounds(k)), k == 2)
        out[str(k)] = z
        print(k, z["all"]["rank_minus_half"])
        for name, v in z.items():
            if "rank" in v:
                print(
                    f"{name:20} {v['clips']:3} {v['uploaders']:3} {v['wins']:3}  "
                    + " ".join(f"{w:.3f}" for w in v["rank"].values())
                )
        print("lag", " ".join(f"{v['rank']['mix']:.3f}" for v in z["shift"].values()))
    save(HERE / "results.json", out)
