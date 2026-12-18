import metrics as m
import moments as e
import numpy as np
import pytest
from rooks import Group, Mark


def brute(hit):
    vals = [(a, b, hit[a, b]) for a, b in zip(*np.nonzero(hit), strict=True)]
    out = []
    for i, (a, b, p) in enumerate(vals):
        for c, d, q in vals[i + 1 :]:
            if c - a <= 50 and b != d:
                out.append(e.Item(a * 20000 + 10000, tuple(sorted((b, d))), float(p) * float(q)))
    return e.suppress(out)


def test_all_combinations():
    rng = np.random.default_rng(385)
    for k in range(18):
        x = np.where(rng.uniform(size=(150, 6)) < 0.05, rng.random((150, 6)), 0.0)
        if k % 2:
            x = np.round(x, 1)
        z = e.peaks(x)
        assert e.suppress(e.dyads(z)) == brute(z)


def test_one_to_one_and_boundary():
    z = [e.Item(500000, (1, 2), 0.8), e.Item(800000, (1, 2), 0.7)]
    ref = [e.Item(650000, (1, 2), kind="overlap")]
    assert e.match(z, ref) == ["overlap", ""]
    assert e.match(z, [e.Item(650001, (1, 2), kind="separate")]) == ["", "separate"]
    assert e.match(z, [e.Item(650000, (1, 4), kind="overlap")]) == ["", ""]
    assert len(e.suppress(z + [e.Item(550000, (3, 4), 0.95)])) == 1
    assert len(e.suppress(z)) == 2


def test_reference_annotation_types():
    g = Group(("R", "S", "T"), (), ())
    marks = [
        Mark(0, 300000, "R", False),
        Mark(1000000, 1210000, "T", False),
        Mark(2000000, 3000000, "Pls", False, comment="T, S"),
        Mark(4000000, 5200000, "Pls", False, comment="T, R"),
    ]
    lone, both = e.actual(g, marks)
    assert [a.names for a in lone] == [(0,), (2,), (1,), (2,)]
    assert {r.names for r in both} == {(0, 2), (1, 2)}


def test_weighted_bootstrap_ap():
    z = {"day": np.array([0, 2, 0, 1, 0, 1]), "right": np.array([1, 0, 0, 1, 1, 1])}
    weights = np.random.default_rng(387).multinomial(3, [1 / 3] * 3, 100)
    cap = np.arange(len(weights)) % 8 + 1
    other = np.array(
        [np.repeat(z["right"], w[z["day"]])[:n].sum() for w, n in zip(weights, cap, strict=True)]
    )
    np.testing.assert_array_equal(m.redraw(z, weights, cap, 13), other)
    assert m.ap(z["right"], 8) == pytest.approx((1 + 0.5 + 0.6 + 4 / 6) / 8)
