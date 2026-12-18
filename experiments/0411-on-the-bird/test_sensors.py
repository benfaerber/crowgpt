import numpy as np
import sensors as v


def test_grid():
    assert v.to_us(96) == 4000
    assert v.to_us(1) == 42


def test_clean():
    a = np.array([0, 80_000, 140_000, 240_000, 400_000])
    b = np.array([190_000])
    assert [e.tolist() for e in v.clean(a, b, "remove")] == [[0, 80_000, 400_000], []]
    assert [e.tolist() for e in v.clean(a, b, "join")] == [[0, 240_000, 400_000], [190_000]]


def test_mispair():
    d = {7: [np.array([55, 85]), np.array([5, 15, 90])], 8: [np.array([5]), np.array([40])]}
    t, s, g = v.streams(d, permutation=1, lengths={7: 100, 8: 80})
    assert t.tolist() == [40, 55, 5, 5, 15]
    assert s.tolist() == [1, 0, 0, 1, 1]
    assert g.tolist() == [0, 0, 1, 1, 1]
    t, s, g = v.streams(d, permutation=1, lengths={7: 100, 8: 80}, same=True)
    assert t.tolist() == [5, 15, 55, 5, 40]
