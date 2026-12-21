"""Learn from actions shown without sound. Hold out every previously screened uploader."""

import json
import random
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0238-silent-solicitation"))

# isort: split
from displays import marks
from sheets import deck
from silent import OUT as SOURCE
from silent import ClipIndex, Run, signature

OUT = SOURCE.parent / HERE.name


def inputs(r):
    v = ClipIndex.of(r["key"])
    scene = v.scene_general
    crop = v.crop_general
    frames = v.scene_frame / v.fps
    indices = v.crop_det
    pos = np.searchsorted(v.scene_frame, v.det_frame[indices])
    box = v.det_box[indices]
    area = np.sqrt(np.maximum(0, np.prod(box[:, 2:] - box[:, :2], 1)))
    ok = (v.det_score[indices] > 0.4) & v.labelled(("bird",))[indices] & (area > 0.05)
    count = np.bincount(pos[ok], minlength=len(scene))
    center = np.zeros_like(scene)
    np.add.at(center, pos[ok], crop[ok])
    center /= np.maximum(count[:, None], 1)
    center[count == 0] = scene[count == 0]
    dims = np.zeros(len(scene))
    np.maximum.at(dims, pos[ok], area[ok])
    features = np.column_stack([scene, center])
    return frames, features, count, dims


def training(g):
    x, y, w = [], [], []
    known = []
    for r in g:
        t, m, _, _ = inputs(r)
        known.append(m[:, :768])
        if r["kind"] not in ["D", "C", "P"]:
            continue
        for target, k in [(1, "active"), (0, "inactive")]:
            ix = np.zeros(len(t), bool)
            for a, b in r[k]:
                ix |= (t >= a) & (t < b)
            if not ix.any() or (target and r["kind"] != "D"):
                continue
            x.append(m[ix])
            y.extend([target] * int(ix.sum()))
            w.extend([1 / np.sqrt(ix.sum())] * int(ix.sum()))
    model = LogisticRegression(C=4.0, max_iter=500, class_weight="balanced").fit(
        np.row_stack(x), y, sample_weight=np.array(w)
    )
    return model, np.row_stack(known)


def evaluate(r, model, txt, known):
    t, m, count, width = inputs(r)
    whole, crops = m[:, :768], m[:, 768:]
    trait = (0.72 * whole + 0.28 * crops) @ txt
    learned = model.decision_function(m)
    local = learned - np.mean(learned)
    movement = np.r_[0.0, np.linalg.norm(whole[1:] - whole[:-1], axis=1)]
    mvt = np.maximum(movement, np.r_[movement[1:], 0])
    # Downweight very large changes (often cuts).
    value = (
        0.90 * learned
        + 0.42 * local
        + 0.23 * trait
        + 0.8 * (count >= 2)
        + 0.28 * (count >= 1)
        + 0.6 * np.minimum(1.0, width * 4)
        - 0.34 * (count > 4)
        + 0.40 * np.exp(-(((mvt - 0.50) / 0.22) ** 2))
    )
    j = int(np.argmax(value))
    selected = np.argsort(-value)[: min(4, len(value))]
    score = 0.45 * value[j] + 0.55 * value[selected].mean() + 0.75 * min(r["hint"], 2)
    prev = np.max(whole[selected] @ known.T)
    return r | {"at": float(t[j]), "new": float(score), "same": float(prev)}


def choose(rows, n=500):
    # More than one frame showing a bird. Enrich for pairs on the first pass.
    g = sorted(rows, key=lambda v: -v["new"])
    included = {}
    counts = {}
    for v in g:
        if v["both"] == 0 and v["hint"] == 0:
            continue
        u = v["uploader"]
        if counts.get(u, 0) >= 4 or v["same"] > 0.993:
            continue
        included[v["key"]] = v
        counts[u] = counts.get(u, 0) + 1
        if len(included) == n:
            break
    a = list(included.values())
    random.Random(241).shuffle(a)
    return [v | {"no": i} for i, v in enumerate(a, 1)]


def candidates():
    return json.loads((OUT / "deck.json").read_text())


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    old = {v["uploader"] for v in deck()}
    rows = [
        r
        for r in json.loads((SOURCE / "ranking.json").read_text())
        if r["uploader"] not in old and r["size"] >= 0.055 and r["available"] >= 2
    ]
    prompts = np.load(SOURCE / "text.npy").mean(1)
    txt = (prompts[:2].mean(0) - 0.65 * prompts[2] - 0.35 * prompts[3]) * 100
    model, known = training(marks())
    out = []
    with Run("0241 unseen scenes", ["rank"]).stage("rank") as stage:
        for i, r in enumerate(rows, 1):
            out.append(evaluate(r, model, txt, known))
            if i % 100 == 0 or i == len(rows):
                stage.update(i, len(rows))
    (OUT / "ranking.json").write_text(json.dumps(out))
    choices = choose(out)
    print(
        len(out),
        len(choices),
        len({v["uploader"] for v in choices}),
        signature(choices),
    )
    (OUT / "deck.json").write_text(json.dumps(choices))


if __name__ == "__main__":
    main()
