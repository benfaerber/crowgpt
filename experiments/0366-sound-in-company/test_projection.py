import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from projection import adjust, evaluate, null, pairs, scores  # isort: skip

import numpy as np
from marks import Stratum, signs


def design():
    names = np.array(list("ABCA"))
    date = np.array(["20200201", "20200202", "20200203", "20200203"])
    rows = [
        Stratum(n, d, "p", np.array([2 * k]), np.array([2 * k + 1]))
        for k, (n, d) in enumerate(zip(names, date))
    ]
    data = {
        "start": np.arange(8),
        "name": np.repeat(names, 2),
        "date": np.repeat(date, 2),
        "x": np.arange(8)[:, None],
    }
    return data, rows, np.unique(names)


def test_excluding_bird_and_date():
    data, rows, roster = design()
    v = scores(data, data, rows, rows, ["x"], roster)
    # Last two test clips of A cannot use the other A or C on its date.
    np.testing.assert_array_equal(v[-2:, [0, 2]], 0)
    data["x"][:2] *= -1
    data["x"][4:6] += [999]
    u = scores(data, data, rows, rows, ["x"], roster)
    np.testing.assert_array_equal(u[-2:], v[-2:])


def test_fast_swaps_equal_explicit_refits():
    data, rows, roster = design()
    v = scores(data, data, rows, rows, ["x"], roster)
    p = pairs(rows, roster)
    sims = null(p, v, signs(3), lambda *args: None)
    for k, rule in enumerate(signs(3)):
        q = [
            r
            if rule[np.searchsorted(roster, r.name)] > 0
            else Stratum(r.name, r.stem, r.suffix, r.c, r.a)
            for r in rows
        ]
        s = scores(data, data, q, q, ["x"], roster)
        out, _ = evaluate(pairs(q, roster), s)
        assert np.isclose(sims[k], out["wins"])


def test_holm_and_fixed_direction():
    data, rows, roster = design()
    sims = null(pairs(rows, roster), data["x"], signs(3), lambda *args: None, True)
    assert sims[-1] == 1.0 and np.isclose(sims.mean(), 0.5)
    assert adjust({"a": 0.01, "b": 0.15, "c": 0.2}) == {"a": 0.03, "b": 0.3, "c": 0.3}
