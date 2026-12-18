import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

from collections import defaultdict
from itertools import combinations

ROOT = co.ROOT
OUT = ROOT.parent.parent / "experiments" / HERE.name


def tracks():
    return {q["id"]: co.unpack(q["keypoints_3d"]) for q in co.records("main", ["id", "keypoints_3d"])}


def geometry(q):
    """Batch of arrays [event, time, candidate, landmark, coordinate]."""
    assert q.ndim == 5 and q.shape[-2:] == (5, 3) and q.shape[1] >= 4
    dist = lambda x: np.linalg.norm(x, axis=-1)
    delta = lambda x: np.diff(x, axis=1)
    join = lambda *a: np.concatenate(a, axis=-1)
    vec = lambda i: q[:, :, :, i, :]
    motifs = np.stack([vec(i) - vec(j) for i, j in combinations(range(5), 2)], axis=3)
    ranges = dist(motifs)
    shift = dist(delta(motifs))
    step = dist(delta(q))
    bend = dist(delta(delta(q)))
    relative = join(
        np.mean(shift, axis=1),
        np.max(shift, axis=1),
        np.std(ranges, axis=1),
        np.mean(abs(delta(ranges)), axis=1),
        np.mean(dist(delta(delta(motifs))), axis=1),
        np.max(abs(delta(ranges)), axis=1),
        dist(motifs[:, -1] - motifs[:, 0]),
        np.mean(dist(delta(q - vec(2)[:, :, :, None, :])), axis=1),
    )
    # Mean landmark distances and vertical components, with world translation removed.
    shape = join(np.mean(ranges, axis=1), np.mean(motifs[..., 2], axis=1))
    head_tail = join(
        step.mean(1),
        np.max(step, axis=1),
        bend.mean(1),
        np.max(bend, axis=1),
        dist(q[:, -1] - q[:, 0]),
        step[:, 0],
        step[:, -1],
    )
    all_features = join(relative, shape, head_tail)
    parts = {"all": all_features, "relative": relative, "shape": shape, "moving": head_tail}
    out = {}
    for label, x in parts.items():
        ranks = np.sign(x[:, :, None] - x[:, None, :]).mean(2)
        out[label] = join(x, ranks)
    out["beak"] = np.median(shift[..., 0], axis=1)[:, :, None]
    out["head"] = np.median(step[..., 1], axis=1)[:, :, None]
    out["tail"] = np.median(step[..., 4], axis=1)[:, :, None]
    return out


def features(rows, points, progress=None):
    buckets = defaultdict(list)
    for i, r in enumerate(rows):
        v = points[r["id"]]
        assert len(v) == r["n_frames"] and v.shape[1] in [3, 4] and np.isfinite(v).all()
        buckets[v.shape].append(i)
    matrices = {}
    done = 0
    for group in buckets.values():
        for start in range(0, len(group), 500):
            ids = group[start : start + 500]
            v = geometry(np.stack([points[rows[i]["id"]] for i in ids]))
            for key, x in v.items():
                if key not in matrices:
                    matrices[key] = np.full((len(rows), 4, x.shape[-1]), np.nan, np.float32)
                matrices[key][ids, : x.shape[1]] = x
            done += len(ids)
            if progress:
                progress.update(done, len(rows))
    return matrices


def fit(x, valid, target, train, test):
    from sklearn.ensemble import HistGradientBoostingClassifier

    model = HistGradientBoostingClassifier(
        max_iter=70,
        learning_rate=0.1,
        max_leaf_nodes=11,
        min_samples_leaf=80,
        l2_regularization=2.0,
        early_stopping=False,
        random_state=529,
        max_bins=64,
    )
    mask = valid & train[:, None]
    model.fit(x[mask], target[mask])
    out = np.full(valid.shape, -np.inf, dtype=float)
    use = valid & test[:, None]
    out[use] = model.decision_function(x[use])
    return out[test]


def predictions(x, group, labels, progress=None):
    methods = ["all", "relative", "shape", "moving"]
    folds = np.unique(group)
    valid = np.isfinite(x["beak"][:, :, 0])
    target = np.arange(4) == labels[:, None]
    assert valid[target].all()
    out = {k: np.where(valid, x[k][:, :, 0], -np.inf) for k in ("beak", "head", "tail")}
    for j, k in enumerate(methods):
        score = np.full(target.shape, -np.inf)
        for i, g in enumerate(folds):
            score[group == g] = fit(x[k], valid, target, group != g, group == g)
            if progress:
                progress.update(j * len(folds) + i + 1, len(folds) * len(methods))
        out[k] = score
    return out


def hits(score, y):
    maxima = np.max(score, axis=1, keepdims=True)
    best = score == maxima
    return best[np.arange(len(y)), y] / best.sum(1)


def matching(rows, y):
    per = defaultdict(list)
    for i, r in enumerate(rows):
        per[r["video_stem"]].append(i)
    pairs = []
    shifted = np.full(len(rows), -1, dtype=int)
    for v in per.values():
        if len(v) < 2:
            continue
        queue = sorted(v, key=lambda i: rows[i]["event_onset_sec"])
        shifted[queue] = np.roll(y[queue], len(v) // 2)
        while len(queue) > 1:
            i = queue.pop(0)
            j = next((q for q in queue if y[q] != y[i]), None)
            if j is None:
                break
            queue.remove(j)
            pairs.append((i, j))
    return np.asarray(pairs), shifted


def grouped(rows, scores, marks):
    y = np.array([r["vocalizer_idx"] for r in rows])
    group = np.array([r["experiment"] for r in rows])
    day = np.array([r["date"] for r in rows])
    times = np.array([co.maximum(r, marks) for r in rows])
    valid = np.isfinite(scores["all"])
    chance = 1 / valid.sum(1)
    pairs, shifted = matching(rows, y)
    rng = np.random.default_rng(529)
    scrambled = np.floor(rng.random(len(y)) * valid.sum(1)).astype(int)
    h = {k: hits(v, y) for k, v in scores.items()}
    h["chance"] = chance

    def describe(sel):
        return (
            {"n": int(sel.sum()), **{k: float(v[sel].mean()) for k, v in h.items()}}
            if sel.any()
            else {"n": 0}
        )

    def part(sel):
        result = {
            "all": describe(sel),
            "shared": describe(sel & (times >= 0.020)),
            "clear": describe(sel & (times < -0.010)),
        }
        ok = sel & (shifted >= 0)
        result["rotate"] = {
            "n": int(ok.sum()),
            "actual": float(h["all"][ok].mean()),
            "shift": float(hits(scores["all"][ok], shifted[ok]).mean()),
            "random": float(hits(scores["all"][ok], scrambled[ok]).mean()),
        }
        a, b = pairs[sel[pairs[:, 0]]].T
        masses = {}
        for k, p in scores.items():
            d = p[a, y[a]] - p[a, y[b]] + p[b, y[b]] - p[b, y[a]]
            masses[k] = co.rm.rates(d)
        result["matched"] = {"n": len(a), **masses}
        return result

    pieces = []
    speakers = 0
    for g in np.unique(group):
        sel = group == g
        k = part(sel)
        k["speaker"] = [describe(sel & (y == z)) | {"channel": int(z)} for z in np.unique(y[sel])]
        speakers += sum(v["all"] > v["chance"] for v in k["speaker"])
        k["day"] = [describe(sel & (day == d)) for d in np.unique(day[sel])]
        pieces.append(k)
    return {
        "total": part(np.ones(len(y), bool)),
        "cohorts": pieces,
        "speakers_above": speakers,
        "passes": speakers >= 8 and all(m["all"]["all"] >= m["all"]["chance"] + 0.10 for m in pieces),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    job = Run("0529 Watching a quiet movie", ["prepare", "compare", "check"])
    with job.stage("prepare") as stage:
        a, b = co.tables()
        group = np.array([r["experiment"] for r in a])
        y = np.array([r["vocalizer_idx"] for r in a])
        x = features(a, tracks(), stage)
    with job.stage("compare") as stage:
        p = predictions(x, group, y, stage)
        np.savez(OUT / "scores.npz", event=np.array([r["id"] for r in a]), **p)
    with job.stage("check"):
        res = grouped(a, p, co.index(a, b))
        (HERE / "results.json").write_text(json.dumps(res, allow_nan=False, indent=1) + "\n")
    return res
