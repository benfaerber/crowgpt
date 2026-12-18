import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_voices as nv  # isort: skip

import numpy as np


def test_disjoint_filters():
    f = {"opening": np.array([6, 7, -1, 7, 8, 7]), "complete": np.array([1, 1, 0, 1, 1, 1], bool)}
    for k in (
        "ever_pair",
        "ever_short_type",
        "ever_file",
        "ever_uncertain",
        "ever_first_anywhere",
        "ever_shared",
        "prior_pair",
        "prior_uncertain",
        "prior_first_anywhere",
        "prior_shared",
    ):
        f[k] = np.zeros(6, bool)
    f["ever_pair"][0] = True
    f["ever_short_type"][1] = True
    f["ever_uncertain"][3] = True
    a = {"voice": np.array(["A", "B", "C", "D", "Unknown101", "D"])}
    masks = nv.uv.restrictions(a, f)
    assert masks["voice"].tolist() == [False, True, True, True, False, True]
    assert masks["short"].tolist() == [False, False, True, True, False, True]
    assert masks["any"].tolist() == [True, True, False, False, False, True]
    assert nv.uv.once(np.zeros(6, int), f["opening"], masks["voice"] & (f["opening"] >= 0)).tolist() == [
        False,
        True,
        False,
        False,
        False,
        False,
    ]
