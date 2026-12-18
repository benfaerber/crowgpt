import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import feeding as fd  # isort: skip

import json
from itertools import combinations

import numpy as np


def test_conditional_tail():
    x = np.array([1, 3, 4, 2, 1, 1, 4, 5, 1.0])
    y = np.array([0, 1, 0, 1, 0, 0, 1, 1, 1], bool)
    g = np.repeat([0, 1, 2], [4, 4, 1])
    a = fd.pair_score(x, y, g)["rank"]
    values = []
    for indices in combinations(range(len(y)), y.sum()):
        z = np.isin(np.arange(len(y)), indices)
        if all(z[g == j].sum() == y[g == j].sum() for j in range(3)):
            values.append(fd.pair_score(x, z, g)["rank"])
    r = fd.reference(x, y, g)
    assert r["arrangements"] == len(values) == 36
    assert r["at_least"] == sum(c >= a for c in values)


def test_leave_code_out():
    x = np.array([1, 0, 4, 0, 6, 0])
    y = x > 0
    g = np.repeat([8, 9, 10], 2)
    z = fd.held(x, y, g)
    assert z["tp"] == 2 and z["fp"] == 0 and z["cut_range"] == [1, 4]


def test_reported_ranges():
    r = json.loads((fd.HERE / "results.json").read_text())
    z = r["D_followup"]
    assert max(z["food"]) == 17 and min(z["hawk"]) == 23
    assert sum(z["food"]) == 98 and sum(z["hawk"]) == 1359
    assert len(z["food"]) * len(z["hawk"]) == r["counts"]["D"]["all"]["wins"] == 288
    assert r["acoustic"]["duty"]["reference"]["arrangements"] == 819
    assert r["acoustic"]["duty"]["same_month"]["wins"] == 23
