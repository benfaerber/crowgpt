import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mate_order as m  # isort: skip

import numpy as np


def row(i, day, positions=(1, 2, 3), kind="tet"):
    return [
        m.ps.Series(
            "female",
            i,
            day,
            kind,
            r,
            j,
            (str(j),),
            "a",
            p,
            p,
            1.0,
            {"full": np.array([100000, 500000, 900000])},
        )
        for j, (r, p) in enumerate(zip(m.ps.RELATIONS, positions, strict=True))
    ]


def test_position_adjustment_and_no_self_calibration():
    b = [row(i, 1) for i in range(6)]
    x = np.array([[0.0, 0.0, 0.0]] + [[3.0, 1.0, 2.0]] * 5)
    result = m.residual(b, x)
    assert np.allclose(result[0], [-1, 1, 0])
    assert np.allclose(result[1], [2.2, 1.8, 2.0])
    assert m.count(b[0][0]) == 2


def test_switch_requires_same_rival():
    b = [row(0, 1), row(0, 2, (2, 1, 3))]
    x = np.array([[4.0, 2.0, 0.0], [5.0, 0.0, 0.0]])
    assert m.match_order(b, x)["early_late"] == [2.0, 5.0]
    assert m.match_order(b, x)["matched"] == 1


def test_daily_prediction_and_design_condition():
    b = [row(i, t) for i in range(6) for t in (1, 2)]
    hits, ranks = m.daily(b, m.values(b, lambda s: -s.position))
    assert hits[:, :, 0].sum() == 12 and (ranks[:, :, 1] == 0.5).all()
    assert m.reference(m.allowed(b), hits.sum(1))["n"] == 1
    assert m.reference(np.ones((6, 3), bool), hits.sum(1))["p"] == 1 / 729
