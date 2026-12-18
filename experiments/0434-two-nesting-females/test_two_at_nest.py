import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import two_at_nest as tn  # isort: skip

import numpy as np


def test_exact_runs():
    v = tn.alternation(np.array([0, 1, 0, 1]))
    assert v["changes"] == 3 and v["at_least"] == 2 and v["orders"] == 6
    assert v["expected"] == 2


def test_constant_bias_and_ties():
    y = np.array([0, 0, 1])
    a = tn.assignment(y, np.array([2.0, 3.0, 4.0]))
    assert a["single"] == 1 / 3 and a["joint"] == 1
    b = tn.assignment(y, np.zeros(3))
    assert b["single"] == b["joint"] == 0.5
    assert tn.assignment(y[:2], np.ones(2))["joint"] is None


def test_interval_membership_by_onset():
    z = np.array([3591.999, 3592, 3606.999, 3607]) * tn.SEC
    assert tn.focused({"start": z}).tolist() == [False, True, True, False]
