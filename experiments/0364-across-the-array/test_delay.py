import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from arrival import WIDTH, split_peaks
from location import condition, graph, quality, same_block


def test_known_delays_for_each_pair_and_half():
    x = np.random.default_rng(364).normal(size=19200)
    wave = np.column_stack([x, np.roll(x, 201), np.roll(x, 20), x])
    p = split_peaks(wave)
    np.testing.assert_array_equal(p[:, 0, 0], -201)
    np.testing.assert_array_equal(p[:, 1, 0], 20)
    np.testing.assert_array_equal(p[:, 2, :], 0)


def test_prefer_repeated_delay_then_best_weaker_peak():
    p = np.zeros((2, 3, 3, 2))
    p[0, :, 0] = [0, 0.2]
    p[0, :, 1] = [4, 0.15]
    p[1, :, 0] = [-210, 0.08]
    p[1, :, 1] = [8, 0.15]
    i, j = np.array([0]), np.array([1])
    assert quality(p, i, j)[0] == 4
    p[0, 1, 1, 0] += 25
    assert quality(p, i, j)[0] == 210
    assert quality(p, i, j, level=0.09)[0] == -1
    assert quality(p, i, j, stable=False)[0] == 4


def test_boundaries_and_single_opportunity():
    files = np.array(["one"] * 4 + ["two"])
    b, p = condition(files, np.array([0, 23, 24, 320, 2]), [1, 0, 1, 0, 0], True)
    np.testing.assert_array_equal(b, [0, 0, 1, 4, 0])
    np.testing.assert_array_equal(p, [0.5, 0.5, 1, 0, 0])
    _, p = condition(files, np.ones(5), [1, 0, 1, 0, 0], False)
    np.testing.assert_array_equal(p, [0.5] * 4 + [0])


def test_no_cross_file_or_partial_blocks():
    data = {
        "start": np.array([0, WIDTH - 1, WIDTH, WIDTH + 100, WIDTH + 300, WIDTH + 300]),
        "stem": np.array(["a"] * 5 + ["b"]),
        "complete": np.array([1, 1, 1, 1, 0, 1], bool),
    }
    np.testing.assert_array_equal(same_block(data, np.arange(5), np.arange(5) + 1), [1, 0, 1, 0, 0])
    x = np.array([[[0, 3], [3, 0]], [[4, 0], [0, 9]]])
    np.testing.assert_array_equal(graph(x), [[0, 0.5], [0.5, 0]])
