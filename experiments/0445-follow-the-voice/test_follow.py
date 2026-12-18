import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import follow as fl  # isort: skip

import numpy as np
import pytest


def toy():
    return {
        k: np.array(v)
        for k, v in {
            "name": list("AABCABCD"),
            "date": [1] * 4 + [2] * 4,
            "sex": list("fffmffmm"),
            "territory": list("xxxxxxxy"),
            "sha": np.arange(8),
        }.items()
    }


def test_matches_day_bird_and_demographics():
    d = toy()
    c = fl.rd.cases(d, match=("sex",), block="territory")
    assert len(c) == 2 and len(c[0].correct) == 2
    assert list(c[1].rivals) == ["A"]
    triples = fl.rd.draw(c, 123, n=20)
    assert triples.shape == (3, 40)
    q, i, j = triples
    assert np.array_equal(d["name"][q], d["name"][i])
    assert (d["name"][q] != d["name"][j]).all()
    assert (d["sex"][q] == d["sex"][j]).all()
    d["sha"][-1] = d["sha"][0]
    with pytest.raises(AssertionError):
        fl.rd.cases(d)


def test_positive_margin_and_independent_scaling():
    x = np.array([[0.0, 0.1], [0.0, 0.0], [1.0, 0.3]])
    u = fl.rd.margin(x, np.array([[0], [1], [2]]))
    w = fl.rd.fit(u, 0.1)
    assert float((u @ w)[0]) > 0
    d = {"ear": x, "spectrum": x[:, :1]}
    p = fl.rd.scales(d, [0, 1])
    p["weights"] = np.array([1.0, 2.0, -1.0])
    z = fl.rd.normalize(d, p)
    y = fl.rd.coefficients(p)
    dd = fl.distance(z, y, np.array([0, 0]), np.array([1, 2]), step=1)
    assert np.allclose(dd[:, 1] + dd[:, 2], dd[:, 0])
    assert np.allclose(dd[:, 4] + dd[:, 5], dd[:, 3])
    assert z[2, 2] == 5
    assert np.isclose(dd[0, 3], 1.0)
    assert fl.rd.seal(p) == fl.rd.seal(dict(reversed(list(p.items()))))


def test_all_combinations_equal_rivals_and_enumeration():
    d = toy()
    c = fl.rd.cases(d, match=("sex",), block="territory")
    s = np.ones((8, 8, 1))
    s[4, 0] = 0
    s[5, 2] = 0
    z = fl.evaluate(s, ["voice"], c)
    assert z["triples"] == 4 and z["bird_voice"] == [0.75, 1.0]
    ref = fl.date_permutation(d, c, s, ("sex",))
    assert ref["p"] == 0.5 and ref["score"] == 0.875
    assert ref["arrangements"] == 2
    s[:] = 2
    assert fl.date_permutation(d, c, s, ("sex",))["p"] == 1


def test_new_identity_is_an_allowed_shuffle():
    d = toy()
    c = fl.rd.cases(d)
    s = (d["name"][:, None] != d["name"][None, :]).astype(float)[:, :, None]
    z = fl.date_permutation(d, c, s, ())
    assert z["score"] == 1 and z["arrangements"] == 6 * 24 and z["p"] == 1 / 24
    assert fl.evaluate(s, ["voice"], c)["score"]["voice"] == 1


def test_score_matrix_also_includes_new_later_queries_for_permutations():
    d = toy()
    d["ear"] = d["spectrum"] = d["length"] = d["level"] = np.arange(8, dtype=float)[:, None]
    c = fl.rd.cases(d)
    p = fl.rd.scales(d, np.arange(4))
    p["weights"] = np.ones(2)
    s, _ = fl.scores(d, p, c, new_queries=True)
    assert np.isfinite(s[7, :4]).all() and np.isnan(s[7, 4:]).all()
    assert fl.date_permutation(d, c, s, ())["arrangements"] == 144
