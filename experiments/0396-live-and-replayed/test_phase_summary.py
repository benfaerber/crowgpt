import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import phase_summary as p


def test_nearby_starts_are_counted_once_and_keep_boundaries():
    t = np.array([0, 10, 15, 100_000, 150_000, 6, 7])
    seg = np.array([0, 0, 0, 0, 0, 1, 1])
    info = p.inventory(
        {
            "t": t,
            "end": t + 100000,
            "segment": seg,
            "day": seg,
            "side": np.array([0, 1, 1, 0, 1, 0, 0]),
            "rows": 8,
            "mismatch": 0,
            "gaps": 0,
        }
    )
    assert info["near_50"] == 3 and info["calls"] == 7
    assert info["days"] == 2 and info["counts"] == [4, 3]


def test_match_same_females_and_preserve_zeros():
    design = {27 + i: ("live", (str(i), str(i + 10))) for i in range(6)}
    design.update({3000 + i: ("yoked", (str(i),)) for i in range(6)})
    design[1000] = ("fixed", ("0",))
    info = {k: {"calls": 100, "near_50": 0, "median_duration": 0.1, "span_hours": 2} for k in design}
    stats = {k: np.zeros((100, 6), dtype=np.int64) for k in design}
    for k, rows in stats.items():
        if k != 1000:
            rows[:, 0] = 100
            if k < 1000:
                rows[0, 2] = 20_000_000
    report = p.analysis(design, stats, info)
    assert report["live_transfer"] and report["live_over_yoked"]
    assert report["groups"]["live"]["matched"]["all"]["n"] == 6
    assert report["groups"]["fixed"]["included"] == 0
    assert p.analysis(design, stats, info, 0)["groups"]["fixed"]["pooled"] is None
    assert not p.analysis(design, stats, info, guard=True)["live_transfer"]
