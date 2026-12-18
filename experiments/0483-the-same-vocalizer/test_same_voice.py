import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import same_voice as sv  # isort: skip

from types import SimpleNamespace

import numpy as np


def simple():
    c = SimpleNamespace(bird=np.array([1, 1, 2, 3]), goal=np.full(4, 1), age=np.zeros((4, 11)))
    n = np.zeros((5, 11), int)
    n[:, [3, 4, 5]] = np.array([[10, 2, 20], [4, 1, 10], [4, 1, 2], [6, 1, 1], [4, 1, 1]])
    w = n.copy()
    w[0, 5] = 0
    w[1, 3] = 0
    w[2, 3] = 0
    w[3, 4:6] = 0
    n[4, 3] = 0
    w[4, 3] = 0
    h = sv.Cells(np.array([0, 0, 1, 2, 3]), np.arange(5), n, w)
    return c, h


def test_weighting_and_missing_rows():
    c, h = simple()
    r = sv.contrast(c, h)
    assert r["groups"] == 4 and r["days"] == 3 and r["speakers"] == 4
    assert r["differences"] == [-0.625, 1.0]
    assert sv.contrast(c, h, target=True) is None
    h.n[1, 1] = 7
    assert sv.contrast(c, h, target=True)["delta"] == -1.0


def test_match_ago_bins():
    c, h = simple()
    c.age[0, [3, 4, 5]] = [5, 4, 6]
    r = sv.contrast(c, h, "matched", (1, 3))
    assert r["differences"] == [-0.75, 1.0]
    assert sv.contrast(c, h, "never", (1, 3))["differences"] == [-1.0, 1.0]
    assert sv.contrast(c, h, "all", (3, 1)) is None


def test_correction_only_moves_differences():
    c, h = simple()
    off = np.zeros((4, 11))
    off[:, 3] = 0.1
    off[:, 4:6] = 0.05
    y = sv.contrast(c, h, "all", (1, 3), offset=off)
    assert np.allclose(y["differences"], [-0.575, 1.05])
