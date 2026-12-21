"""Align 5 Hz visual detections with patch centers. Do not inspect the frames."""

import sys

import numpy as np
from unseen import HERE, OUT, Run, sample

sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))
from voice_transfer import display_model, hand_models, video_rows

# isort: split
from silent import ClipIndex

CACHE = OUT / "opportunity"


def visible(z):
    ok = z.labelled(("bird",)) & (z.det_score > 0.4)
    pos = z.det_frame[ok]
    box = z.det_box[ok]
    size = np.sqrt(np.prod(np.clip(box[:, 2:] - box[:, :2], 0, 1), 1))
    width = np.zeros(z.frames)
    np.maximum.at(width, pos, size)
    # Keep the largest apparent bird and largest other bird with limited overlap.
    best = np.full(z.frames, -1, dtype=int)
    ii = np.flatnonzero(size == width[pos])
    np.maximum.at(best, pos[ii], ii)
    large = box[best[pos]]
    a = np.maximum(large[:, :2], box[:, :2])
    b = np.minimum(large[:, 2:], box[:, 2:])
    cross = np.prod(np.maximum(0, b - a), axis=1)
    union = width[pos] ** 2 + size**2 - cross
    other = np.where(cross < 0.60 * union, size, 0)
    small = np.zeros(z.frames)
    np.maximum.at(small, pos, other)
    return width, small


def align(c, m):
    path = CACHE / f"{c.key}.npz"
    if path.exists():
        return
    with np.load(OUT / f"{c.key}.npz") as a:
        t = a["t"] + 0.225 + float(a["offset"])
        x = a["feat"]
        level = a["level"]
        mismatch = abs(float(a["sec"]) - c.duration_s)
        ok = abs(float(a["offset"])) <= 0.1 and mismatch <= 0.25
    z = ClipIndex.of(c.key)
    sizes = visible(z)
    index = (
        np.rint(np.nan_to_num(t) * z.fps).astype(int)[:, None] + np.arange(-2, 3)
    ).clip(0, z.frames - 1)
    metrics = {
        k: f.decision_function(x) if len(x) else np.empty(0) for k, f in m.items()
    }
    tmp = path.with_suffix(".tmp.npz")
    np.savez(
        tmp,
        t=t,
        ok=ok,
        level=level,
        big=sizes[0][index],
        second=sizes[1][index],
        **metrics,
    )
    tmp.replace(path)


def main():
    CACHE.mkdir(exist_ok=True)
    m = hand_models() | {"gesture": display_model(video_rows())}
    g = sample()
    with Run("0244 matching visibility", ["align"]).stage("align") as stage:
        for i, c in enumerate(g, 1):
            align(c, m)
            if i % 100 == 0 or i == len(g):
                stage.update(i, len(g))


if __name__ == "__main__":
    main()
