import sys
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidates import normal, np, overlaps, singles, weight  # isort: skip

from assignments import match_groups
from graphs import concordance, first, highest, make, normalize, redraw
from rooks import Group, Mark


def case():
    return Group(("a", "b", "c", "d", "e"), tuple("mmmff"), ((0, 1, 2), (3, 4)))


def test_permutation_matches_direct_order_and_ties():
    g = case()
    x = np.zeros((5, 5))
    x[0, 2] = x[2, 0] = 0.5
    x[2, 1] = x[1, 2] = 0.5
    x[0, 1] = x[1, 0] = 0.6
    x[3, 4] = x[4, 3] = 0.8
    assert first(g, x) == 4  # c tied between a and b.
    orders = np.array(list(permutations(range(5))))
    y = x[orders[:, :, None], orders[:, None, :]]
    np.testing.assert_array_equal(first(g, x, orders), first(g, y))
    assert first(g, np.zeros_like(x)) == 0
    assert concordance(x, np.zeros_like(x)) == (0.5, 5)


def test_ordered_weights():
    p = np.array([0.4, 0.4, 0.9, 0.8])
    event = np.array([0, 0, 1, 1])
    assert np.allclose(weight(event, p), [0.4, 0.4, 9 / 17, 8 / 17])
    table = {"weight": weight(event, p), "event": event}
    np.testing.assert_array_equal(highest(table), [True, False, True, False])
    table.update(
        first=np.array([0, 0, 0, 1]),
        second=np.array([1, 2, 2, 0]),
        stem=np.array(["20201010a"] * 2 + ["20201011a"] * 2),
    )
    g = case()
    right = {"overlap": np.array([True, False, True, False])}
    args = g, ["20201010", "20201011"], {"overlap": table}, right
    all_ = make(*args, "combined")
    np.testing.assert_allclose(all_[:, 1], make(*args, "correct")[:, 1] + make(*args, "errors")[:, 1])
    assert np.isclose(all_[0, 0].trace(), 1.6) and np.isclose(all_[1, 0].trace(), 2)
    assert np.isclose(all_[1, 1, 0, 1], 8 / 17)
    np.testing.assert_allclose(redraw(all_, np.array([[2, 0]]))[0], normalize(2 * all_[0]))


def test_pair_assignment_keeps_stronger_unique():
    m = [
        Mark(150000, 950000, "Pls", False, comment="b,a"),
        Mark(2000000, 3100000, "Pls", False, comment="a,b"),
        Mark(4000000, 4200000, "Pls", False, comment="a,b,c"),
    ]
    p = {
        "peak": np.array([0.1, 0.9, 0.2, 0.8]),
        "start": np.array([150000, 200000, 2000000, 4000000]),
        "end": np.array([950000, 1000000, 3100000, 4200000]),
        "stem": np.array(["x"] * 4),
        "mixed": np.ones((4, 5)) * 0.5,
    }
    np.testing.assert_array_equal(
        match_groups(case(), {"x": m}, p), [[-1, -1], [0, 1], [-1, -1], [-1, -1]]
    )
    z = overlaps(dict(p, alone=p["mixed"]))
    assert len(z["event"]) == 24
    assert len(set(zip(z["first"], z["second"]))) == 6


def test_anonymous_candidates():
    rng = np.random.default_rng(374)
    v = rng.random((2, 5))
    p = {
        "stem": np.array(["x", "x"]),
        "start": np.array([100, 500000]),
        "end": np.array([90000, 900000]),
        "channels": np.array([4, 4]),
        "db": rng.normal(size=(2, 4)),
        "gcc": rng.normal(size=(2, 4)),
        "ear": rng.normal(size=(2, 20)),
        "spectrum": rng.normal(size=(2, 20)),
        "mic": np.array([1, 2]),
    }
    d = {
        "pairs": np.array([[0], [1], [499900]]),
        "broad": normal(v),
        "voice": normal(v),
        "mixed": v,
        "alone": v,
    }
    s, t = singles(p, d, np.ones((2, 3)))
    assert len(s["first"]) == 6 and np.all(t["first"] != t["second"])
    perm = np.array([2, 0, 1, 4, 3])
    s2, t2 = singles(p, {k: a if k == "pairs" else a[:, perm] for k, a in d.items()}, np.ones((2, 3)))
    for a, b in [(s, s2), (t, t2)]:
        np.testing.assert_allclose(a["features"], b["features"], atol=1e-12)
        np.testing.assert_array_equal(a["first"], perm[b["first"]])
