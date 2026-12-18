import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import return_time as rt  # isort: skip

import json
from itertools import product
from types import SimpleNamespace

import numpy as np


def toy(i, j, x, y, g, kind):
    a, b = [SimpleNamespace(place=g, flee=k) for k in (x, y)]
    return rt.Pair(1, kind, a, b, i, j, True)


def test_windows_brute_recovery():
    z = [
        toy(0, 1, 200, 650, "a", "Aerial"),
        toy(1, 0, None, 180, "b", "Seet"),
        toy(1, 2, 80, 100, "b", "Aerial"),
        toy(2, 1, 650, 200, "a", "Seet"),
    ]
    score = rt.grid(z)
    for i in [0, 1, 78, 111, 842, 3000, 5150]:
        a, b = rt.GRID[i]
        for row, p in enumerate(z):
            want = sum(
                (1 if j == k else -1) * int(a <= t - g <= b)
                for j, t in enumerate(p.outcome("flee"))
                if t is not None
                for k, g in enumerate(rt.GAPS)
            )
            assert score[row, i] == want
    assert score[:, rt.GRID.index((120, 260))].tolist() == [2, -1, 0, -2]


def test_exact_balanced_orders():
    z = [toy(i, j, 1, None, "g", "Seet") for i, j in [(0, 1), (1, 0), (2, 3), (3, 2), (3, 0), (0, 3)]]
    all_signs = []
    for signs in product([1, -1], repeat=len(z)):
        short = [p.ia if f == 1 else p.ib for p, f in zip(z, signs, strict=True)]
        if sorted(short) == sorted(p.ia for p in z):
            all_signs.append(signs)
    a = rt.assignments(z)
    assert sorted(map(tuple, a.tolist())) == sorted(all_signs)
    scores = np.array([1, -2, 0, 1, 1, 0])
    assert rt.Counter(a @ scores) == rt.legal(z, scores)


def test_saved_window_tallies():
    r = json.loads((rt.HERE / "results.json").read_text())
    outcomes = r["paired_values"]
    for key in ("Aerial", "Seet", "both"):
        use = [x for x in outcomes if x[1] == key or key == "both"]
        observed = r["fixed"][key]
        assert sum(x[-1] for x in use) == observed["sum"]
        assert sum(x[-1] > 0 for x in use) == observed["wins"]
        assert observed["counts"] == [
            [sum(x[i] is not None and a <= x[i] <= b for x in use) for a, b in ((170, 310), (620, 760))]
            for i in (4, 5)
        ]
    assert len(rt.GRID) == r["reference"]["windows"] == 5151
    assert "tail" not in r["cross"]["overall"]
