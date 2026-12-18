import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transfer as tr  # isort: skip

import numpy as np


def test_graphs_distinct():
    g = list(tr.partitions())
    keys = [tuple(map(tuple, x)) for x, _ in g]
    assert len(g) == len(set(keys)) == 1260
    assert ((1, 2, 3), (4, 5), (6, 7), (8, 9)) in keys


def fake():
    return tr.Series(
        np.array([0]),
        np.array([0]),
        np.array([1]),
        np.array([2]),
        np.array([1]),
        np.array([4]),
        np.array([6]),
        ~np.isin(np.arange(11), [1, 4, 9])[None, :],
    )


def test_eligibility():
    x, y, ok = tr.family_masks(fake(), np.ones((3, 1, 11)), tr.FAM)
    assert ok[0] and np.flatnonzero(x).tolist() == [5] and np.flatnonzero(y).tolist() == [8]
    z = np.ones((3, 1, 11))
    z[2, 0, 8] = 0
    assert not tr.family_masks(fake(), z, tr.FAM)[2].any()


def test_changes_and_supported_names():
    a = {
        "session": np.array([0, 0, 0, 0, 1, 1, 2, 2]),
        "stem": np.array([1, 2, 2, 3, 2, 3, 2, 3]),
        "call": np.array([5, 5, 5, 8, 5, 8, 5, 8]),
        "peck": np.array([0, 1, 0, 0, 1, 1, 0, 0]),
    }
    d = fake()
    r, n = tr.day_rates(a, d, np.ones(8, bool), matched=True)
    assert n[0, 0, 5] == 1 and r[0, 0, 5] == 0
    t = tr.score(d, r, n, tr.FAM)
    assert t["tests"] == 1 and t["effect"] == 1 and t["tail"] == 0.5
