import numpy as np
from tempo import SECOND, Call, Challenge, Profiles, intervals


def test_call_boundaries():
    seq = [(0, "a"), (0.35, "a"), (2.35, "a"), (3, "Inc"), (3.6, "a"), (4.0, "a"), (6.001, "a")]
    records = [
        Call("20201220", round(t * SECOND), round((t + 0.3) * SECOND), k, "A" if k != "Inc" else "NA")
        for t, k in seq
    ]
    assert [x[0] for _, x in intervals(records)] == [350000, 2000000, 400000]
    assert [x[0] for _, x in intervals(records, skip_first=True)] == [2000000]


def test_rank_and_permutations():
    group = Profiles(
        np.array([0, 0, 0, 1, 1]),
        np.array(list("abcab")),
        np.array(list("IJIIJ")),
        np.array([0, 2, 8, 0.4, 1.6]),
        np.ones(5),
    )
    trials = Challenge(group.trials())
    assert trials.birds == 2 and trials.support["comparisons"] == 6
    np.testing.assert_allclose(trials.scores(group.values), 1)
    assert len(group.trials(both_dates=True)) == 4
    assert len(group.trials(same_tree=True)) == 1
    np.testing.assert_allclose(trials.scores(group.values * 0), 0.5)
    shuffled = group.shuffle(np.random.default_rng(17), 10)
    for row in shuffled:
        assert set(row[:3]) == set(group.values[:3])
        assert set(row[3:]) == set(group.values[3:])
    assert not len(Challenge([]).scores(group.values))
