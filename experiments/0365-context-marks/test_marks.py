import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from marks import average, code, signs, strata  # isort: skip

import numpy as np
from correlate import nearest, partner_values
from rooks import Group


def test_exact_categories():
    assert code("apb") == ("a", "pb")
    assert code("cTXp_hop") == ("c", "p")
    assert all(code(k) is None for k in ("cTXp_(maybe?)", "cQpnBP", "ap?", "ca", "cgp", "chase", "abc"))


def test_by_bird_and_suffix():
    d = {"name": list("AAAAAB"), "stem": ["f"] * 3 + ["g"] * 3}
    table = dict(enumerate([("a", "p"), ("c", "p"), ("a", "g"), ("c", "p"), ("c", "p"), ("a", "p")]))
    cells = strata(d, table)
    assert len(cells) == 1 and cells[0].a.tolist() == [0] and cells[0].c.tolist() == [1]
    assert cells[0].weight == 0.5
    np.testing.assert_allclose(
        average([[1, 5], [3, 1], [7, 5]], list("AAB"), [3, 1, 4]), [[1.5, 4], [7, 5]]
    )
    assert np.unique(signs(3), axis=0).shape == (8, 3)


def test_unstable_nearest_skipped_ties_go_earlier():
    p = np.zeros((5, 3, 3, 2))
    p[:, :, :, 1] = 0.15
    p[1] = 0
    d = {
        "peaks": p,
        "name": np.array(list("ABBAC")),
        "start": np.array([0, 800000, 1000000, 2000000, 4000000]),
        "stem": np.array(["f"] * 4 + ["g"]),
        "year": np.full(5, 2020),
    }
    ix, z = nearest(d)
    assert ix.tolist() == [2, -1, 0, 2, -1]
    assert np.isnan(z[-1])
    p = partner_values(d, {2020: Group(tuple("ABC"), ("M",) * 3, ((0, 1),))}, ix)
    np.testing.assert_allclose(p, [1, np.nan, 1, 1, np.nan])
