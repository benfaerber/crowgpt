import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nest_visit as nv  # isort: skip

import numpy as np


def test_swaps_refit_all_other_pairs():
    x = np.array([[1.0, 1.0], [1.0, -1.0], [2.0, 0.0], [1.0, 0.0]])
    ref = nv.refit(x)
    vals = []
    for sign in nv.signs(len(x)):
        u = sign[:, None] * x
        pred = np.array([u[i] @ nv.coef(np.delete(u, i, axis=0)) for i in range(len(u))])
        vals.append(nv.scores(pred).mean())
    assert ref["at_least"] == sum(v >= vals[0] for v in vals)
    assert ref["orders"] == 16
    assert nv.refit(-x)["score"] == ref["score"]


def test_constant_columns_never_get_weights():
    x = np.array([[0.0, 1.0, 2.0], [0.0, 1.0, -2.0]])
    assert np.array_equal(nv.coef(x), [0.0, 1.0, 0.0])
    assert nv.refit(np.zeros((3, 1)))["p"] == 1
    assert nv.held(x, np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]))["p"] == 0.5


def test_cannot_use_held_pair_for_learning_direction():
    x = np.array([[1.0], [1.0], [-10.0]])
    assert nv.refit(x)["score"] == 0
    assert nv.held(x, x)["score"] == 1 / 3


def test_visit_chronology_is_independently_checked():
    import pytest

    w = {"M_IN": "4"}
    a = {"TREATMENT": "A", "MALE_VISIT_N": "1", "TOGETHER_LATENCY_POST_PLAYBACK": "10"}
    b = {"TREATMENT": "B", "MALE_VISIT_N": "4", "TOGETHER_LATENCY_POST_PLAYBACK": "0"}
    assert nv.visit_code(a, w) == "after"
    assert nv.visit_code(b, w) == "before"
    with pytest.raises(AssertionError):
        nv.visit_code(a | {"TREATMENT": "B"}, w)
    with pytest.raises(AssertionError):
        nv.visit_code(b | {"MALE_VISIT_N": "1"}, w)
