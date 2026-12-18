import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nest_comparison as nc  # isort: skip

import numpy as np
import pytest


def fake():
    a = np.tile([0.0, 0.0, 1.0], 4)
    y = np.repeat([2020, 2022], 6)
    return {
        "name": np.repeat(list("abcd"), 3),
        "date": y.astype(str),
        "year": y,
        "stem": y.astype(str),
        "sha": np.arange(12),
        "kind": np.where(a == 1, "selected", "control"),
        "ear": a[:, None],
        "spectrum": a[:, None],
        "mic": a,
        "received": a,
        "start": a * 0,
        "end": a * 60_000 + 500000,
        "margin": np.ones(12) * 1e6,
    }


def test_flip_and_cluster_permutation():
    d = fake()
    r = nc.shuffle(d)
    assert r["pooled"]["score"] == 1
    assert r["p"] == 2 / 16 and r["models"] == 8
    rev = nc.transfer(d, reversals=["a", "b"])
    assert all(r["rank"] == 0 for r in rev.values())


def test_gates_and_splits():
    d = fake()
    assert nc.transfer(d, gate="duration") == {}
    assert nc.transfer(d, gate="channel") == {}
    assert len(nc.transfer(d, gate="level")) == 4
    d["sha"][6] = 0
    with pytest.raises(AssertionError):
        nc.transfer(d)


def test_balance_cells_by_female():
    rows = [
        nc.Cell("A", 1, np.array([0, 1, 2]), np.array([3])),
        nc.Cell("A", 1, np.array([4, 5]), np.array([6, 7, 8, 9])),
        nc.Cell("B", 1, np.array([10]), np.array([11])),
    ]
    i, y, w = nc.training(rows, reverse=["A"])
    assert np.isclose(w[i < 10].sum(), w[i >= 10].sum())
    assert np.isclose(w[y == 0].sum(), w[y == 1].sum())
    assert np.isclose(
        w[i < 4].sum() / w[i == 11].sum(), 2 * rows[0].weight / (rows[0].weight + rows[1].weight)
    )
    assert y[[0, 3, 10, 11]].tolist() == [0, 1, 1, 0]
