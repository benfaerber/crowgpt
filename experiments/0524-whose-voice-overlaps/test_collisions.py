import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collisions as co  # isort: skip

import mask
import numpy as np


def row(n, t, u, lo, hi):
    return {
        "id": f"g/s/{(lo + hi) // 2}/{n}",
        "video_stem": "s",
        "bird_name": n,
        "event_onset_sec": t,
        "event_offset_sec": u,
        "event_onset_frame": lo,
        "event_offset_frame": hi,
    }


def test_match_by_both_clocks():
    r = row("a", 1.0, 1.2, 20, 30)
    v = row("b", 1.1, 1.16, 25, 28)
    v.update(
        dict(zip(co.OTHERS[:5], [["a", "b"], [1.0, 1.1], [1.2, 1.16], [20, 25], [30, 28]], strict=True))
    )
    v["overlap_voc_count"] = 2
    v["overlap_count"] = 2
    assert co.links([r], [v]) == [(r, v)]
    assert co.mid(r, 20, 31, "a") == r["id"]
    assert co.conflict(r, co.index([r], [v]))
    assert not co.conflict(r, co.index([r], [v]), 0.07)


def test_who_and_gap():
    r = row("a", 1.0, 1.2, 20, 30)
    q = row("a", 1.05, 1.10, 21, 25)
    assert mask.entry(r, co.index([r, q], []))["clear_10ms"] == 1
    q["bird_name"] = "b"
    q["event_onset_sec"] = 1.205
    q["event_offset_sec"] = 1.22
    v = mask.entry(r, co.index([r, q], []))
    assert v["clear_10ms"] == v["positive_intersection"] == 0
    assert v["max_intersection_or_negative_gap_ms"] == "-5.000000"


def test_frame_trace():
    x = np.arange(13)
    y = x[5:11]
    a = row("a", 0, 1, 20, 30)
    b = row("b", 0.5, 0.8, 25, 28)
    assert co.pose_match(x, y, a, b)
    assert not co.pose_match(x, y, a, b, -1)
