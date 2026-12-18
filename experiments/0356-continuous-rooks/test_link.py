import numpy as np
from assess import switches
from identities import fit_names
from rooks import SECOND, Group


def test_enrollment_excludes_every_test_day_call():
    x = {
        "start": np.arange(6) * SECOND,
        "margin": np.full(6, SECOND),
        "date": np.repeat(["1", "2", "3"], 2),
        "tone": np.arange(6)[:, None],
    }
    y = np.arange(6) % 2
    target = {"start": np.arange(4), "date": np.repeat("1", 4), "tone": np.arange(4)[:, None]}
    a = fit_names(x, y, target, 2, ("tone",), 1.0)
    y[:2] = 0
    x["tone"][:2] += 300
    b = fit_names(x, y, target, 2, ("tone",), 1.0)
    np.testing.assert_allclose(a, b)


def test_difficult_links_are_in_denominator():
    g = Group(tuple("ABC"), tuple("MFF"), ((0, 1),))
    pred = np.array([0, 1, 0, 2, 1, 0])
    true = np.array([0, 1, 1, -1, 1, 0])
    # Last pair is close on the estimated time line only.
    actual = np.array([0.1, 0.5, 0.9, 0, 1.9, 2.91]) * SECOND
    pairs = np.array([np.arange(5), np.arange(1, 6), np.ones(5)], int)
    result, exact = switches(
        g, {"stem": np.repeat("one", 6)}, true, actual, pairs, pred, np.ones(5, bool)
    )
    assert result["accepted"] == 5 and result["genuine"] == 1
    assert result["same_bird"] == 1 and result["unmatched_or_outside"] == 3
    assert exact.tolist() == [True, False, False, False, False] and result["both_names_mate"] == 1
