import numpy as np
import pytest
from pair_detector import infer, intervals, network
from pair_metrics import Proposal, Truth, combine, compare, propose, reference
from rooks import SECOND, Group, Mark
from twotimes import STEP, target

G = Group(("A", "B", "C"), ("F", "M", "F"), ((0, 1),))
S = "20000101"


def test_group_edges_and_quiet():
    m = Mark(100000, 300000, "Pls", False, comment="A, B")
    v = [m, Mark(400000, 510000, "Ignore", False), Mark(560000, 760000, "Pls", False, comment="A, C?")]
    x = target(G, v, 50)
    assert (x[5:15, 0] == 2).all()
    assert (x[20:26, 0] == -100).all()
    assert (x[28:38, 0] == 3).all()
    assert x[:, 1:].sum() == 8
    refs = list(reference(S, v, G, SECOND))
    assert refs == [Truth(S, 100000, 300000, (0, 1), True, True)]


def test_changing_a_name_cannot_fix_a_duplicate():
    ref = [Truth(S, 200000, 600000, (0, 1), True, True)]
    wrong = Proposal(S, 50000, 600000, (0, 2), False, 0.9, True)
    right = Proposal(S, 200000, 600000, (0, 1), True, 0.8, True)
    result = compare([right, wrong], ref, {S: []})
    assert result[0].right == 1 and result[0].matched
    assert not result[1].matched
    row = combine([(ref, result, [S])])
    assert row["retained"]["both_right"] == 0
    assert row["retained"]["precision"] == 0
    assert row["retained"]["mate_nominated"] == 1


def test_limits_and_denominators():
    ref = [Truth(S, 200000, 600000, (0, 1), True, True), Truth(S, 700000, 990000, (0, 2), False, False)]
    exact = Proposal(S, 200000, 400000, (1, 0), True, 0.8, True)
    early = Proposal(S, 49999, 600000, (0, 1), True, 0.9, True)
    scored = compare([exact, early], ref, {S: []})
    assert not scored[0].matched and scored[1].right == 2
    out = combine([(ref, scored, [S])])["all"]
    assert out["recall"] == out["precision"] == 0.5 and out["average_precision"] == 0.25
    empty = combine([(ref, [], [S])])
    assert empty["precision_interval"] is None
    assert empty["retained"]["precision"] is None


def test_fixed_capacity_and_ranking():
    data = {
        "stem": np.array([S] * 5),
        "start": np.arange(5) * SECOND,
        "end": np.arange(1, 6) * SECOND,
        "peak": np.linspace(0.1, 0.5, 5),
        "mixed": np.array([[1.0, 0.9, 0.1]] + [[0.1, 0.1, 0.2]] * 4),
        "alone": np.array([[0.1, 0.2, 0.3]] * 5),
    }
    model = propose(G, data, "mixed", "mixed", 3600 * SECOND)
    solo = propose(G, data, "mixed", "alone", 3600 * SECOND)
    assert [v.start for v in model] == [v.start for v in solo]
    assert model[0].start == 0 and model[0].names == (0, 1) and solo[0].names == (1, 2)
    assert sum(v.kept for v in model) == 4


def test_model_in_chunks_and_boundaries():
    import torch

    torch.set_num_threads(1)
    x = np.random.default_rng(33).standard_normal((320, 192)).astype("f")
    model = network().eval()
    np.testing.assert_allclose(infer(model, x, 137), infer(model, x), rtol=1e-5, atol=1e-6)
    p = np.zeros((200, 8))
    p[12:27, 2] = 0.75
    p[40:53, 1] = 1
    p[100:103, 2] = 1
    z = intervals(p, len(p) * STEP)
    assert z.shape == (1, 3)
    assert tuple(z[0, :2]) == (12 * STEP, 27 * STEP)
    assert z[0, 2] == pytest.approx(0.75)
