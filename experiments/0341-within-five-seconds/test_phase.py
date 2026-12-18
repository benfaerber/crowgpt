import numpy as np
from phase import Windows, observed
from rooks import SECOND, Group, Mark


def test_windows():
    g = Group(tuple("ABCD"), tuple("MMMM"), ((0, 1),))
    times = [
        (0.1, "A"),
        (0.3, "B"),
        (1.2, "B"),
        (2.2, "A"),
        (3.1, "C"),
        (4.9, "A"),
        (5.0, "B"),
        (5.3, "A"),
        (9.0, "D"),
        (10.0, "Ignore"),
    ]
    events = [Mark(round(t * SECOND), round((t + 0.1) * SECOND), bird, False) for t, bird in times]
    w = Windows.build(g, {"20200111": events})
    # AB has six opportunities, two hits in block 1, one of one in block 2.
    assert np.isclose(w.expected, 0.36)
    assert len(w.close) == 14
    assert w.count(w.close)[0, 1] == 3
    assert w.count(w.close)[1, 0] == 3
    assert w.count(w.close)[0, 2] == 1
    assert w.count(w.close)[0, 3] == 0
    assert np.isclose(w.excess(w.close)[0, 1], (3 - 0.36 * 7) / np.sqrt(4 * 3))
    obs, pair, linked = observed(g, w)
    assert pair.sum() == 7 and linked.sum() == 2 and obs[3] == 2
    sims = w.rotations(g, np.random.default_rng(341), 20000)
    assert np.allclose(sims[1:3].mean(1), 7 * 0.36, atol=0.025)


def test_unknown_barrier():
    g = Group(tuple("ABC"), tuple("FFF"), ((0, 1),))
    times = [(1, "A"), (1.1, "Inc"), (1.2, "B"), (5.2, "A"), (5.3, "B"), (10.0, "Ignore")]
    events = [Mark(round(t * SECOND), round((t + 0.1) * SECOND), bird, False) for t, bird in times]
    assert len(Windows.build(g, {"20200111": events}).edge) == 2
    assert len(Windows.build(g, {"20200111": events}, mode="two").edge) == 1
