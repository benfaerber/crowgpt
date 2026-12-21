"""Solo negative controls and known overlaps with natural or ideal panning."""

import json
import pickle
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from run import candidates
from spatial import HERE, F, separate, stereo


def detect(y):
    s = separate(y)
    if not s:
        return False, []
    return True, list(
        candidates({"id": 0, "who": "", "streams": s, "det": [(0, 1000, 1)]})
    )


def overlay(task):
    i, j, gap, mode = task
    x, y = [audio[k] for k in [i, j]]
    if mode == "pan":
        x = x.mean(1, keepdims=True) * [1, 0.35]
        y = y.mean(1, keepdims=True) * [0.35, 1]
    start = solo[i]["spans"]
    b = start[-1][1] + gap + 100
    if b < start[1][0] + 110:
        return None
    s = b - solo[j]["spans"][0][0]
    z = np.zeros((max(len(x) + 16000, len(y) + 160 * s) + 16000, 2), dtype="f")
    z[16000 : 16000 + len(x)] += x
    trim = max(0, -160 * s)
    z[160 * s + trim : 160 * s + len(y)] += y[trim:]
    sep, cs = detect(z)
    if not cs:
        return "no_entry" if sep else "unseparated"
    a = [t + 100 for t, u in start]
    if len(cs) > 1:
        return "multiple"
    c = cs[0]
    if (
        len(c["a"]) != len(a)
        or max(abs(np.array(c["a"]) - a)) > 10
        or abs(c["b"] - b) > 10
    ):
        return "wrong"
    if (c["gap"] < 0) != (gap < 0):
        return "wrong_side"
    return "recovered"


def main():
    global solo, audio
    src = {r["id"]: r for r in F.solo()}
    with (F.OUT / "features.pkl").open("rb") as f:
        solo = pickle.load(f)
    audio = {}
    for i, r in enumerate(solo):
        y = stereo(src[r["id"]])
        if y.shape[1] != 2:
            continue
        audio[i] = y / max(np.max(abs(y)), 1e-6)
    starts = [i for i in audio if len(solo[i]["spans"]) >= 3]
    rng = np.random.default_rng(151)
    pairs = [
        (i, int(rng.choice([j for j in starts if solo[j]["bird"] != solo[i]["bird"]])))
        for i in starts
    ]
    tasks = [
        (i, j, gap, mode)
        for mode in ["natural", "pan"]
        for gap in [-60, -15, 35, 110]
        for i, j in pairs
    ]
    out = {}
    with (
        F.Run("0151 stereo controls", ["overlay"]).stage("overlay") as stage,
        ProcessPoolExecutor(8) as pool,
    ):
        base = list(pool.map(detect, audio.values(), chunksize=8))
        out["solo"] = {
            "n": len(audio),
            "separated": sum(s for s, c in base),
            "entries": sum(bool(c) for s, c in base),
        }
        # Repeat the same bird after a pause so the negative can have enough pulses.
        repeat = list(
            pool.map(
                detect,
                [
                    np.concatenate([v, np.zeros((8000, 2), dtype="f"), v])
                    for v in audio.values()
                ],
                chunksize=8,
            )
        )
        out["repeat"] = {
            "n": len(audio),
            "separated": sum(s for s, c in repeat),
            "entries": sum(bool(c) for s, c in repeat),
        }
        for n, (t, answer) in enumerate(
            zip(tasks, pool.map(overlay, tasks, chunksize=8)), 1
        ):
            if n % 50 == 0 or n == len(tasks):
                stage.update(n, len(tasks))
            if answer:
                out.setdefault(t[3], {}).setdefault(t[2] * 10, Counter())[answer] += 1
    (HERE / "controls.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out)


if __name__ == "__main__":
    main()
