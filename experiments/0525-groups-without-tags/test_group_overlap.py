import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import group_overlap as go  # isort: skip

import numpy as np


def test_bridge():
    def row(h, t, u):
        return {"bird_name": h, "video_stem": "z", "event_onset_sec": t, "event_offset_sec": u}

    a, b, c, d, e = [
        row(*v)
        for v in [("f", 0, 0.2), ("m", 0.1, 0.31), ("z", 0.28, 0.5), ("h", 0.5, 0.72), ("m", 0.6, 0.9)]
    ]
    t = go.co.index([a, b, c, d, e], [])
    assert go.earliest([a, c, d, e], t) == [a, d]


def test_preference():
    x = {"n": 100, "file": 1, "day": 2, "id": "x"}
    near = x | {"file": 3}
    same = x | {"n": 120}
    bad = x | {"n": 79}
    assert go.match([x, x, x], [near, bad, same]) == [(x, same), (x, near)]


def test_trim():
    x = np.random.default_rng(525).normal(size=(2 * go.PAD + 768, 5)).astype(np.float32)
    r = {
        "id": "x",
        "experiment": "a",
        "video_stem": "v",
        "date": 1,
        "vocalizer_idx": 0,
        "bird_name": "a",
        "event_onset_sec": 0,
        "event_offset_sec": 768 / go.SR,
    }
    q = go.measure(x, r, go.co.index([r], []))
    assert q["n"] == 768 and q["fraction"] == 0
    assert go.measure(x[:-1], r, go.co.index([r], [])) is None
