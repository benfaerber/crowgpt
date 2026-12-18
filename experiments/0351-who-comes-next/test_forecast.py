import numpy as np
from forecast import daily, examples, prefixes, top
from rooks import SECOND, Group, Mark

G = Group(tuple("ABCD"), tuple("MFMF"), ((0, 1),))


def bird(t, name):
    return Mark(round(t * SECOND), round((t + 0.1) * SECOND), name, False)


def test_no_lookahead():
    files = {
        "20200101-A": [bird(0, "A"), bird(0.4, "C")],
        "20200102-A": [bird(0, "A"), bird(0.6, "B")],
        "20200102-B": [bird(1, "A"), bird(1.2, "B")],
    }
    v = examples(G, files)
    assert len(v.day) == 2 and v.opportunities == 4
    np.testing.assert_array_equal(v.inputs[0], v.inputs[1])
    # The first day's C is still the only historical match.
    assert list(v.candidates[0]) == [1, 2, 3]
    assert all(v.inputs[:, :, -1].argmax(1) == 1)
    assert not v.inputs[:, :, 0].any()
    files["20200102-B"][-1] = bird(1.2, "D")
    files["20200103"] = [bird(0.4, "D"), bird(0.5, "B")]
    w = examples(G, files)
    np.testing.assert_array_equal(v.inputs, w.inputs[:2])
    assert w.target[1] != v.target[1] and w.target[0] == v.target[0]


def test_barriers_and_delay():
    events = [
        bird(0, "C"),
        bird(0.1, "Pls"),
        bird(0.2, "A"),
        bird(0.8, "B"),
        bird(1.400001, "C"),
        bird(1.5, "A"),
        bird(1.9, "A"),
    ]
    v = examples(G, {"20200101": [], "20200102": events})
    assert list(v.target) == [1]
    assert list(examples(G, {"20200101": [], "20200102": events}, slow=True).target) == [2]
    p, i, prior, _, overlap, _ = list(prefixes(G, events))[1]
    assert (p, i, overlap) == (2, 0, False)
    assert prior[2, -1] == 1
    np.testing.assert_allclose(prior[2, 0], np.exp(-0.3))


def test_ties_and_dates():
    values = top(
        np.array([[2, 2, 2], [1, 2, 0], [1, 2, 0]]), np.array([[1, 0, 0], [0, 1, 0], [0, 1, 0]], bool)
    )
    np.testing.assert_allclose(values, [1 / 3, 1, 1])
    assert daily(np.array([1, 2, 2]), {"score": values}).mean() == 2 / 3
