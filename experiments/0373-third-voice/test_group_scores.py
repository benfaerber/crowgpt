import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from group_scores import (
    Contrast,
    calendar,
    contrasts,
    holm,
    matches,
    np,
    permute,
    reduce_files,
    rescore,
    score,
    tally,
)


def sample():
    truth = np.array([[1, 1, 1, 0], [1, 1, 0, 0], [1, 1, 0, 1], [1, 1, 0, 0], [1, 1, 1, 0]], bool)
    return {
        "stem": np.array(["20200101a"] * 4 + ["20200102b"]),
        "start": np.arange(5) * 4_000_000,
        "end": np.arange(5) * 4_000_000 + [125000, 100000, 100000, 99000, 100000],
        "names": truth,
        "mixed": truth * 0.8 + np.array([0, 0.03, 0.04, 0.06]),
        "alone": truth.astype(float),
        "margin": np.array([60000, 30000, 70000, 49000, 60000]),
    }


def test_eligibility():
    v = sample()
    records = list(contrasts(v))
    assert len(records) == 3
    assert [(r.first, r.second) for r in records] == [(0, 1), (2, 1), (2, 3)]
    assert records[0].metrics == (1, 1, 1, 1)
    assert records[1].metrics == (1, 0.5, 1, 1)
    assert all(r.pair == (0, 1) for r in records)
    assert all(not r.guarded for r in records)
    (swap,) = contrasts(v, True)
    assert swap.guarded and swap.separated and swap.metrics == (1,)
    v["mixed"][2] = v["mixed"][0]
    assert next(contrasts(v, True)).metrics == (0.5,)
    assert tally([v])[3]["mixed"]["all_correct"] == 2


def test_assignment():
    d = sample()
    a = matches(d, [0, 2, 4])
    np.testing.assert_array_equal(a, [[1, 0, 1], [0, 1, 0], [1, 0, 1]])
    assert a.mean() == 5 / 9
    # The two possible assignments of a pair have scores zero and one.
    perm = permute(a[:2, :2], np.random.default_rng(234), 16000)
    assert set(perm) == {0, 1} and abs(perm.mean() - 0.5) < 0.02


def test_nested_weights():
    rows = [Contrast("20200101a", (0, 1), 0, j, (1,), False, True) for j in range(1, 99)]
    rows.extend(
        [
            Contrast("20200101b", (0, 1), 0, 1, (0,), False, True),
            Contrast("20200102a", (0, 1), 0, 1, (0,), False, True),
            Contrast("20220101a", (0, 1), 0, 1, (1,), False, True),
        ]
    )
    rng = np.random.default_rng(29)
    assert np.isclose(score(rows, rng)["rate"], 2 / 3)
    days, counts, sums = reduce_files(rows)
    assert counts.shape == (3, 2)
    np.testing.assert_allclose(
        rescore(counts, sums[:, :, 0], np.array([[1, 1, 1], [2, 0, 1], [0, 2, 1], [0, 0, 3]])),
        [2 / 3, 0.75, 0.5, 1],
    )
    draws = calendar(rng, days, 100)
    assert np.all(draws[:, 0] + draws[:, 1] == 2) and np.all(draws[:, 2] == 1)
    assert holm([0.6, 0.4]) == [0.8, 0.8]
