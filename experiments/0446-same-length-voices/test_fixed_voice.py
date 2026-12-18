import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixed_voice as fv  # isort: skip

import numpy as np


def example():
    d = {
        "y": np.array([0, 0, 1, 2, 0, 1, 2]),
        "samples": np.array([5000, 5500, 5240, 5501, 10000, 5700, 4100]),
        "form": np.array([0, 0, 1, 0, 0, 1, 0]),
    }
    score = (d["y"][:, None] != d["y"][None, :]).astype(float)
    s = np.repeat(score[:, :, None], len(fv.LABELS), axis=-1)
    tr = np.arange(7) < 4
    return d, s, tr, ~tr


def test_five_millisecond_cutoff_and_unrestricted_queries():
    a = fv.paired(*example(), 5)
    assert a["rivals"] == [2, 1, 1] and a["reference_pairs"] == 2
    assert a["arrangements"] == 6 and a["combinations"] == 4
    assert a["results"]["start"] == {"p": 1 / 6, "score": 1.0, "at_least": 1}
    assert fv.paired(*example(), 5, True)["rivals"] == [1, 0, 1]
    assert fv.paired(*example(), None)["reference_pairs"] == 5


def test_no_support_gets_half_credit():
    z = fv.paired(*example(), 1)
    assert z["bird_scores"] == [1, 0.5, 1] and z["combinations"] == 2
    assert fv.paired(*example(), 0)["results"]["end"]["p"] == 1


def test_roles_reversed_and_ties():
    d, s, train, query = example()
    a = fv.paired(d, s, query, train, None)
    assert a["reference_pairs"] == 3 and a["combinations"] == 8
    s[:] = 0.0
    a = fv.paired(d, s, train, query, 5)
    assert a["results"]["start"]["p"] == 1 and a["results"]["start"]["score"] == 0.5
