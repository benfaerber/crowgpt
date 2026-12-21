"""Silent annotation counts and screen for repeated footage around each new join."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from observations import HERE, by, clips, originals, read, tally
from screen import OUT, Run, frame_grid, library

# isort: split
from marked import save


def earlier_windows():
    rows = []
    for r in originals().values():
        if r["kind"] not in ("D", "P"):
            continue
        for t in r["contacts"]:
            a = max(t - 1.5, 0)
            n = min(24, int((r["clip"].duration_s - a - 0.04) * 8))
            if n >= 8:
                rows.append({"key": r["key"], "a": a, "n": n})
    return rows


def frames(v):
    z = frame_grid(v["key"], v["a"], v["n"] / 8, v["n"], 96, 72)
    assert len(z) == v["n"]
    return np.asarray(z, dtype=np.float32).mean(axis=-1)[:, 4:-4, 4:-4]


def match(a, b):
    # New interval spans eight successive frames around the first join.
    # Scan all offsets of each older window. Both absolute brightness
    # and the way successive frames change can expose a replay.
    m = np.lib.stride_tricks.sliding_window_view(b, len(a), axis=0).transpose(
        0, 3, 1, 2
    )
    diff = m - a
    dev = np.abs(diff).mean(axis=(1, 2, 3))
    movement = np.abs(np.diff(diff, axis=1)).mean(axis=(1, 2, 3))
    j = np.argmin(dev + movement)
    return float(dev[j]), float(movement[j])


def check():
    library()
    new = [
        r
        for tag in "DP"
        for r in read(tag)
        if any(q["grade"] == "I" for q in r["observed"])
    ]
    old = earlier_windows()
    tests = new + old
    images = []
    with (
        Run("0266 Checking for replays", ["compare"]).stage("compare") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        for i, v in enumerate(pool.map(frames, tests), 1):
            images.append(v)
            stage.update(i, len(tests))
    scores = []
    for i, r in enumerate(new):
        k = round((r["observed"][0]["on"] - r["a"]) * 8)
        n = max(0, min(k - 3, r["n"] - 8))
        crop = images[i][n : n + 8]
        assert match(crop, images[i]) == (0, 0)
        for j, v in enumerate(tests):
            if j == i:
                continue
            if (
                j < len(new)
                and r["key"] == v["key"]
                and min(r["a"] + n / 8 + 1, v["a"] + v["n"] / 8)
                - max(v["a"], r["a"] + n / 8)
                > 0
            ):
                continue
            a, b = match(crop, images[j])
            scores.append(
                {
                    "i": i,
                    "j": j,
                    "same_clip": r["key"] == v["key"],
                    "a": a,
                    "b": b,
                    "score": a + b,
                }
            )
    save(OUT / "matches.json", sorted(scores, key=lambda r: r["score"]))
    return {
        "previous_landmarks": len(old),
        "new_landmarks": len(new),
        "pair_checks": len(scores),
        "min_average_pixel_error": min(x["a"] for x in scores),
        "min_combined_error": min(x["score"] for x in scores),
        "exact_matches": sum(x["a"] == 0 for x in scores),
    }


def main():
    h = [
        r
        for tag in "DP"
        for r in clips(read(tag))
        if any(q["eligible"] and q["grade"] == "I" for q in r["touch"])
    ]
    z = {tag: tally(tag) for tag in "DP"}
    z["uploaders"] = len(by(h, "uploader"))
    z["clips"] = len(h)
    z["replay"] = check()
    print(z["uploaders"], z["replay"])
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
