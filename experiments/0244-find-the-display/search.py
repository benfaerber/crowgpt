"""Make comparable pairs, with a single pair per uploader."""

import json
from collections import Counter

import numpy as np
from opportunity import CACHE, OUT, ClipIndex, Run, sample
from unseen import OLD

FIELDS = ["t", "level", "size", "small", "reviewed", "gesture", "any_crow"]
NAMES = ["reviewed", "gesture"]


def opportunities(c, stats, big=0.11, small=0.065):
    with np.load(CACHE / f"{c.key}.npz") as f:
        stats["files"] += 1
        stats["patches"] += len(f["t"])
        stats["empty"] += int(len(f["t"]) == 0)
        if not f["ok"]:
            stats["offset_or_duration"] += 1
            return
        z = dict(f)
    v = z["t"]
    good = (v >= 1.55) & (v <= c.duration_s - 1.6) & (z["level"] > -75)
    z["size"] = np.median(z["big"], 1)
    z["small"] = np.median(z["second"], 1)
    good &= ((z["big"] >= big) & (z["second"] >= small)).sum(1) >= 3
    stats["eligible_centers"] += sum(good)
    if not good.any():
        return
    stats["eligible_clips"] += 1
    z = {key: z[key][good] for key in FIELDS}
    a, b = np.where(z["t"][:, None] - z["t"][None, :] >= 5 - 1e-6)
    if not len(a):
        return
    stats["time"] += 1
    for key, limit in [("size", 1.5), ("small", 1.75)]:
        m = z[key][a] / z[key][b]
        mask = (m >= 1 / limit) & (m <= limit)
        a, b = a[mask], b[mask]
    if not len(a):
        return
    stats["size_matched"] += 1
    keep = abs(z["level"][a] - z["level"][b]) <= 1
    if not keep.any():
        return
    stats["level_matched"] += 1
    stats["eligible_pairs"] += keep.sum()
    return z, a[keep], b[keep]


def pair(key, uploader, z, a, b, name):
    s = z[name]
    i, j = np.where(s[a] >= s[b], a, b), np.where(s[a] >= s[b], b, a)
    k = np.argmax(s[i] + 0.25 * (s[i] - s[j]))
    top, control = int(i[k]), int(j[k])
    u, v = float(s[top]), float(s[control])
    return {
        "key": key,
        "uploader": uploader,
        "axis": name,
        "target": {s: float(z[s][top]) for s in FIELDS},
        "control": {s: float(z[s][control]) for s in FIELDS},
        "order": u + 0.25 * (u - v),
    }


def inventory(g, **kw):
    candidates = []
    stats = Counter()
    with Run("0244 sound contrasts", ["pair"]).stage("pair") as stage:
        for i, c in enumerate(g, 1):
            q = opportunities(c, stats, **kw)
            if q:
                candidates.extend(pair(c.key, c.uploader, *q, name) for name in NAMES)
            if i % 100 == 0 or i == len(g):
                stage.update(i, len(g))
    stats["available_uploaders"] = len({z["uploader"] for z in candidates})
    return sorted(candidates, key=lambda z: (-z["order"], z["key"])), dict(stats)


def show(v):
    for name in NAMES:
        chosen = {}
        for z in v:
            if z["axis"] == name:
                chosen.setdefault(z["uploader"], z)
        g = list(chosen.values())
        print(name, len(g))
        for i in (10, 50, 100, 150, len(g)):
            u = g[:i]
            print(
                i,
                "target, control, any crow, size, small",
                np.round(
                    [
                        np.mean([r[k][s] for r in u])
                        for k, s in [
                            ("target", name),
                            ("control", name),
                            ("target", "any_crow"),
                            ("control", "any_crow"),
                            ("target", "size"),
                            ("target", "small"),
                        ]
                    ],
                    3,
                ),
            )


def scene(v):
    z = ClipIndex.of(v["key"])
    ix = [
        np.argmin(abs(z.scene_frame / z.fps - v[k]["t"])) for k in ["target", "control"]
    ]
    return z.scene_general[ix]


def unique(v, n=150, other=80):
    # Match on visual vectors only to screen for copies. Keep the first of any repeated pair.
    seen = set()
    count = Counter()
    out = []
    prev = json.loads((OLD / "deck.json").read_text()) + json.loads(
        (OLD.parent / "0241-independent-displays" / "deck.json").read_text()
    )
    bank = []
    with Run("0244 compare scenes", ["duplicates"]).stage("duplicates") as stage:
        for j, r in enumerate(prev, 1):
            bank.append(ClipIndex.of(r["key"]).scene_general)
            if j % 100 == 0:
                stage.update(j, len(v) + len(prev))
        mat = np.vstack(bank)
        for j, r in enumerate(
            [z for name in NAMES for z in v if z["axis"] == name], len(prev) + 1
        ):
            if j % 25 == 0 or j == len(prev) + len(v):
                stage.update(j, len(v) + len(prev))
            if count[r["axis"]] >= (n if r["axis"] == "reviewed" else other):
                continue
            if r["uploader"] in seen:
                continue
            x = scene(r)
            if x[0] @ x[1] > 0.993:
                count["within"] += 1
                continue
            if np.max(mat @ x.T) > 0.993:
                count["earlier"] += 1
                continue
            mat = np.vstack([mat, x])
            out.append(r)
            seen.add(r["uploader"])
            count[r["axis"]] += 1
    return out, dict(count)


def main():
    v, stats = inventory(sample())
    print(stats)
    show(v)
    pairs, count = unique(v)
    print(count)
    (OUT / "pairs.json").write_text(
        json.dumps(
            {"stats": stats, "dedup": count, "pairs": pairs},
            default=lambda x: x.item(),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
