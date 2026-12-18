import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twice_heard as th  # isort: skip

import numpy as np


def test_pair_balances_main_effects_and_ties():
    dist = np.array([[1.0, 4.0, 2.0], [2.0, 8.0, 3.0]])
    assert np.array_equal(th.pair(dist), np.array([[0.5, 0, 0.5], [1, 0.5, 1], [0.5, 0, 0.5]]))
    assert np.allclose(th.pair(dist), th.pair(dist + np.array([[8], [2]]) + [2, 1, 3]))
    assert np.all(th.pair(np.full_like(dist, 1.0e100)) == 0.5)
    dist[0, 1] = 1.0e100
    assert np.all(th.pair(dist) == 0.5)


def test_single_delays_match_brute_force_and_full_profile_sign():
    refs = [np.array([v, v + 500]) for v in range(110000, 710000, 100000)]
    x = np.array([99999, 101000, 123000, 205000])
    y = np.array([780000, 800000, 675000])
    brute = np.mean(
        [th.query_matrix(refs, np.array([a]), np.array([b])) for a in x[1:] for b in y], axis=0
    )
    assert np.allclose(th.single(refs, x, y), brute)
    assert th.query_matrix(refs, x, y)[0, 5] == 1
    assert np.all(th.single(refs, x, np.array([])) == 0.5)


def test_same_subject_pair_has_one_vote():
    m = np.triu(np.ones((6, 6)), 1) + np.eye(6) * 0.5
    out, v = th.summarize({(0, 1): [m] * 10, (0, 2): [m.T]})
    assert v[0] == 0.5 and v.shape == (720,)
    assert out[0]["sets"] == 10


def test_source_exclusion_in_all_candidates():
    def row(i, kind, speaker, t):
        return th.ps.Series(
            "male",
            i,
            t,
            kind,
            "mate",
            speaker,
            (str(kind) + str(speaker),),
            "B",
            2,
            1,
            10.0,
            {"full": np.array([110000 + 10000 * speaker])},
        )

    series = [
        row(0, "stack", 0, 2),
        row(1, "stack", 0, 2),
        row(0, "tet", 0, 1),
        row(1, "tet", 1, 1),
        row(1, "tet", 0, 1),
        row(2, "tet", 0, 1),
    ]
    _, _, pool = next(th.choices(series, "male", exclude=True))
    assert not len(pool[0]) and not len(pool[2]) and pool[1].tolist() == [120000]
