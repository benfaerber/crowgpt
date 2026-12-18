import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seet_score as ss  # isort: skip

import json
from itertools import product

import numpy as np


def test_signs_keep_territory():
    x = [1, 1, -1, 1, 0, -1]
    g = ["one", "two", "two", "three", "three", "three"]
    r = ss.st.signed(x, g)
    assert r["units"] == 3 and r["arrangements"] == 8 and r["at_least"] == 4
    assert r["wins"] == 3 and r["ties"] == 1 and np.isclose(r["equal_unit"], 2 / 3)
    v = ss.st.signed([1, -1, 1, 1, 0], [0, 0, 0, 1, 1])
    assert v["at_least"] == sum(i / 3 + j / 2 >= 1 / 3 + 1 / 2 for i, j in product((-1, 1), repeat=2))


def test_cutoff_and_ties():
    assert ss.cutoff(np.array([0.1, 0.4, 0.6, 0.7]), np.array([0, 1, 0, 1])) == 0.4
    z = ss.compare_pairs([1, 3, 4], [4, 1, 1])
    assert z["n"] == 3 and z["ties"] == 1 and z["score"] == 1 / 6


def test_persisted_reactions():
    r = json.loads((ss.st.HERE / "results.json").read_text())
    for k in ["2", "3"]:
        t = np.asarray(r[k]["paired_values"])
        assert len(t) == len(set(t[:, 1])) == 30 and len(set(t[:, 0])) == 18
        assert np.sum(t[:, 2] == 1) == 15
        for col, name in [(4, "scan"), (6, "reaction")]:
            sign = 1 if col == 4 else -1
            v = ss.st.signed(sign * (t[:, col + 1] - t[:, col]), t[:, 0])
            assert v["tail"] == r[k]["pairs"]["all"][name]["tail"]
    assert (
        len(
            set(np.asarray(r["2"]["paired_values"])[:, 1])
            & set(np.asarray(r["3"]["paired_values"])[:, 1])
        )
        == 21
    )
