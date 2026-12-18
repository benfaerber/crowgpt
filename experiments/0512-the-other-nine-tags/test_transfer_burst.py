import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transfer_burst as b  # isort: skip

import numpy as np
import pytest


def test_burst_has_requested_frames_and_shift_direction():
    x = np.ones(1000)
    x[498:505] = 2
    y = b.info(x, np.array([10.0]))
    assert y.shape == (1, 81)
    mid = b.mo.MID
    assert y[0, mid] == pytest.approx(np.log(2))
    assert y[0, mid + 2] == pytest.approx(-0.5 * np.log(2))
    assert y[0, mid - 2] == pytest.approx(-0.5 * np.log(2))
    assert np.allclose(b.info(x * 1e-5, np.array([10.0])), y)
    with pytest.raises(AssertionError):
        b.info(x, np.array([0.1]))


def test_allocations_exclude_development():
    s = {i: int(i in b.ADULT) for i in range(1, 11)}
    s[8] = -100
    r = b.allocation(s)
    assert r["tail"] == 1 and r["n"] == 126 and r["wins"] == 20
    assert r["per_site"]["diff"] == 1 and r["per_bird"]["diff"] == 1
    assert b.allocation({i: 1 for i in s})["tail"] == 126


def test_exact_group_weight_and_ties():
    x = np.tile(np.array([1.0, 1.0, -1.0])[:, None], (1, 81))
    r = b.shuffle(x, np.array([0, 0, 1]), draws=1200)
    assert r["tail"] == 1201 and r["group_scores"] == [1.0, -1.0]
    assert r["mean"] == pytest.approx(1 / 3) and r["event_rank"] == 0.5


def test_maximum_cardinality_matching():
    a = np.array([[0.4, 0.1, 0, 0], [0.31, 0.1, 0, 0], [0.6, 0.1, 0, 0]])
    c = np.array([[0.365, 0.1, 0, 0], [0.499, 0.1, 0, 0], [0.5, 0.1, 0, 0.25]])
    z = b.match((a, np.arange(3), np.array([5, 6, 9])), (c, np.arange(3), np.array([1, 2, 3])))
    assert z["n"] == 2 and z["a"] == 0.5 and z["b"] == 0.5 and z["wins"] == 1
