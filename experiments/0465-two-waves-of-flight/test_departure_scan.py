import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import departure_scan as ds  # isort: skip

import numpy as np


def test_only_timed_flights_move():
    m = np.array([[0, 9, 0, 16], [0, 0, 0, 0], [11, 0, 0, 0]])
    out = ds.conditional(m, 71, draws=1500)
    assert out["birds"] == 1 and out["fixed"]["expect"] == 0.5
    assert out["fixed"]["local"] == 1501
    assert ds.rank_test(m)["score"] == 1 and ds.rank_test(m)["tail"] == 1


def test_long_minus_short():
    m = np.array([[0, 0, 14, 15], [1, 2, 3, 4]])
    k, t = ds.grid(m)
    A = ds.components(m)[:, (k == 2) & (t == 14)]
    assert A.ravel().tolist() == [2, 0]
    assert ds.delays(m)["late"] == [0, 0, 0, 1]
    assert ds.rank_test(m)["birds"] == 1
    assert ds.rank_test(m)["tail"] == 1 / 3


def test_ties_and_overlapping_sets():
    m = np.array([[4, 4, 4, 4], [0, 0, 0, 0], [0, 0, 0, 0], [4, 4, 4, 4]])
    assert ds.rank_test(m)["score"] == 0.5
    assert ds.scan(m, np.array([1, 1, 2, 2]))["tail"] == 1
    assert ds.conditional(m, 1, draws=100)["best"]["tail"] == 1
