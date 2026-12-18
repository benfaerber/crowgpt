import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0522-microphones-only"))
import spatial as sp  # isort: skip
import numpy as np

rm = sp.rm
sr = sp.tm.SR
bp = rm.ag.bp
Run = rm.Run

import hashlib
import io
from collections import Counter, defaultdict

ROOT = sp.tm.pw.ROOT.parent / "outside-aviary-trios"
COMMON = [
    "id",
    "date",
    "video_stem",
    "bird_name",
    "bird_color",
    "experiment",
    "vocalizer_idx",
    "n_frames",
]
TIMES = ["event_onset_sec", "event_offset_sec", "event_onset_frame", "event_offset_frame"]
OTHERS = [
    "overlap_caller_bird_names",
    "overlap_caller_onset_sec",
    "overlap_caller_offset_sec",
    "overlap_caller_onset_frame",
    "overlap_caller_offset_frame",
    "overlap_count",
    "overlap_voc_count",
]


def records(t, columns):
    import pyarrow.parquet as pq

    return [
        x
        for f in sorted((ROOT / t).glob("*.parquet"))
        for x in pq.read_table(f, columns=columns, use_threads=False).to_pylist()
    ]


def unpack(y):
    return np.load(io.BytesIO(y), allow_pickle=False)


def tables():
    main = records("main", COMMON + ["audio_path"])
    a = records("views", COMMON + TIMES)
    b = records("extra", COMMON + TIMES + OTHERS)
    assert (len(main), len(a), len(b)) == (33625, 33625, 3784)
    shared = {r["id"]: r for r in main}
    assert sorted(shared) == sorted(r["id"] for r in a)
    for r in a:
        q = shared[r["id"]]
        assert all(q[k] == r[k] for k in COMMON if k != "n_frames")
        r["audio_path"] = q["audio_path"]
        r["n_context"] = r["n_frames"]
        r["n_frames"] = q["n_frames"]
    return a, b


def paths():
    return {r["rfilename"] for r in json.loads((ROOT / "main.json").read_text())["siblings"]}


def rank(r):
    return hashlib.sha256(("0525/" + r["id"]).encode()).hexdigest()


def sample(s, n=1024):
    available = paths()
    return sorted(
        [
            v
            for g in sorted({r["experiment"] for r in s})
            for v in sorted(
                (r for r in s if r["experiment"] == g and r["audio_path"] in available), key=rank
            )[:n]
        ],
        key=rank,
    )


def ident(r):
    return (r["video_stem"], r["bird_name"], r["event_onset_sec"], r["event_offset_sec"])


def mid(r, u, v, bird):
    return r["id"].rsplit("/", 2)[0] + "/" + str((u + v) // 2) + "/" + bird


def others(r):
    own = ident(r)
    pairs = []
    matches = 0
    for name, start, end, u, v in zip(*(r[k] for k in OTHERS[:5]), strict=True):
        x = (r["video_stem"], name, start, end)
        if x == own:
            matches += 1
        else:
            pairs.append((x, mid(r, u, v, name)))
    assert matches == 1 and len(pairs) + 1 == r["overlap_voc_count"]
    return pairs


def intersection(x, y):
    assert x[0] == y[0]
    return min(x[3], y[3]) - max(x[2], y[2])


def index(a, b):
    marks = defaultdict(set)
    for r in a + b:
        marks[r["video_stem"]].add(ident(r))
    for r in b:
        for x, _ in others(r):
            marks[x[0]].add(x)
    return marks


def maximum(r, marks):
    x = ident(r)
    return max((intersection(x, y) for y in marks[x[0]] if y[1] != x[1]), default=-999)


def conflict(r, marks, limit=0.02):
    return maximum(r, marks) >= limit


def links(a, b, limit=0.02):
    # One record per definition of a second call. Verify exact seconds and mid-frame.
    known = {v["id"]: v for v in a}
    pairs = []
    for r in b:
        for x, target in others(r):
            if target not in known or x[1] == r["bird_name"]:
                continue
            assert x == ident(known[target])
            if intersection(x, ident(r)) >= limit:
                pairs.append((known[target], r))
    return pairs


def one_per_main(a, b):
    kept = {}
    for u, v in links(a, b):
        key = (-intersection(ident(u), ident(v)), v["id"])
        if u["id"] not in kept or key < kept[u["id"]][0]:
            kept[u["id"]] = key, u, v
    return [(x, y) for key, x, y in sorted(kept.values(), key=lambda q: q[1]["id"])]


def profile(tab, marks):
    v = np.asarray([maximum(r, marks) for r in tab])
    limits = {str(ms): int((v >= ms / 1000).sum()) for ms in [-20, -10, 0, 1, 20, 50, 100]}
    keep = [r for r, q in zip(tab, v, strict=True) if q >= 0.02]
    distinct = {
        key: len({r[key] for r in keep}) for key in ["video_stem", "date", "bird_name", "experiment"]
    }
    overlap_fraction = [
        m / (r["event_offset_sec"] - r["event_onset_sec"])
        for m, r in zip(v, tab, strict=True)
        if m >= 0.02
    ]
    return {
        "n": len(tab),
        "limits": limits,
        "any": int((v > 0).sum()),
        "distinct": distinct,
        "half_or_more": int(sum(q >= 0.5 for q in overlap_fraction)),
        "median_fraction": float(np.median(overlap_fraction)) if keep else None,
        "rounded_20": int((np.rint(v * 1000) >= 20).sum()),
    }


def pose_match(x, y, rx, ry, offset=0):
    # Both arrays here are the tight, one-frame-padded, inclusive versions.
    u = rx["event_onset_frame"] - 1
    v = ry["event_onset_frame"] - 1 + offset
    assert len(x) == rx["event_offset_frame"] - rx["event_onset_frame"] + 3
    assert len(y) == ry["event_offset_frame"] - ry["event_onset_frame"] + 3
    lo = max(u, v)
    hi = min(u + len(x), v + len(y))
    return bool(lo < hi and np.array_equal(x[lo - u : hi - u], y[lo - v : hi - v]))


def poses(a, b, pairs):
    m = {r["id"]: r["keypoints_3d"] for r in records("main", ["id", "keypoints_3d"])}
    t = {r["id"]: r["keypoints_3d"] for r in records("extra", ["id", "keypoints_3d"])}
    agree = Counter()
    for r in records("views", ["id", "keypoints_3d"]):
        x = unpack(m[r["id"]])
        y = unpack(r["keypoints_3d"])
        if len(x) == len(y):
            agree["equal_length"] += int(np.array_equal(x, y))
        else:
            agree["trim_one"] += int(np.array_equal(x, y[1:-1]))
    same = np.zeros((len(pairs), 3), int)
    unequal = []
    for i, (u, v) in enumerate(pairs):
        x = unpack(m[u["id"]])
        y = unpack(t[v["id"]])
        same[i] = [pose_match(x, y, u, v, delta) for delta in [-1, 0, 1]]
        if not same[i, 1]:
            t0 = u["event_onset_frame"]
            t1 = v["event_onset_frame"]
            lo = max(t0, t1)
            hi = min(t0 + len(x), t1 + len(y))
            unequal.append(float(np.mean(x[lo - t0 : hi - t0] == y[lo - t1 : hi - t1])))
    return {
        "main_to_context": dict(agree),
        "shared_exact_minus_one_fixed_plus_one": same.sum(0).tolist(),
        "coordinate_agreement_when_unequal": np.quantile(unequal, [0, 0.5, 1]).tolist()
        if unequal
        else [],
    }


def audit(a, b):
    both = a + b
    keys = {ident(r): r for r in both}
    ids = {r["id"]: r for r in both}
    assert len(both) == len(keys) == len(ids)
    assert all(
        mid(r, r["event_onset_frame"], r["event_offset_frame"], r["bird_name"]) == r["id"] for r in both
    )
    assert all(
        r["event_onset_sec"] < r["event_offset_sec"]
        and r["event_onset_frame"] <= r["event_offset_frame"]
        for r in both
    )
    groups = {r["id"]: label for tab, label in [(a, "main"), (b, "other")] for r in tab}
    counts = Counter()
    nonunique = Counter()
    for r in b:
        for p, row_id in others(r):
            assert keys.get(p) == ids.get(row_id)
            counts[groups.get(row_id, "unknown")] += 1
            if p in keys:
                nonunique[row_id] += 1
    all_marks = index(a, b)
    own_marks = index(a, [])
    no_double = sum(maximum(r, own_marks) > 0 for r in a)
    cohorts = sorted({r["experiment"] for r in a})
    pieces = {}
    for label, tab in [("main", a), ("other", b)]:
        grouped = []
        for k in cohorts:
            rows = [r for r in tab if r["experiment"] == k]
            stats = profile(rows, all_marks)
            stats["by_channel"] = []
            for i in sorted({r["vocalizer_idx"] for r in rows}):
                selected = [v for v in rows if v["vocalizer_idx"] == i]
                stats["by_channel"].append(
                    [i, len(selected), sum(conflict(r, all_marks) for r in selected)]
                )
            grouped.append(stats)
        pieces[label] = {"all": profile(tab, all_marks), "groups": grouped}
    pair = links(a, b)
    unique = {r["id"] for r, t in pair}
    assert unique == {r["id"] for r in a if conflict(r, all_marks)}
    available = paths()
    result = {
        "distinct_ids": len(ids),
        "distinct_including_partner_only": sum(map(len, all_marks.values())),
        "main_internal": no_double,
        "other_one_name": sum(r["overlap_count"] < 2 for r in b),
        "references": dict(counts),
        "repeated_references": sum(v > 1 for v in nonunique.values()),
        "matched_links": len(pair),
        "longer_main": sum(
            x["event_offset_sec"] - x["event_onset_sec"] > y["event_offset_sec"] - y["event_onset_sec"]
            for x, y in pair
        ),
        "by_table": pieces,
        "available": sum(r["audio_path"] in available for r in a),
        "available_shared": sum(r["audio_path"] in available and r["id"] in unique for r in a),
        "sample_shared": sum(r["id"] in unique for r in sample(a)),
    }
    return result, pair


def main():
    job = Run("0524 Group intervals", ["join", "poses"])
    with job.stage("join"):
        a, b = tables()
        out, pairs = audit(a, b)
    with job.stage("poses"):
        out["poses"] = poses(a, b, pairs)
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
