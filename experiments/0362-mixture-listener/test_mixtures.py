import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pytest
import torch
from mixtures import FRAMES, HOP, Batch, Listener, ensemble, paint, predict
from pair_score import blend, quartile
from wavebank import prepare, restore, store


def test_partial_mask_and_cropping():
    x = np.zeros(6 * HOP)
    mask = np.zeros((2, 6))
    paint(x, mask, np.ones(4 * HOP), 1, -2 * HOP, 0.5)
    np.testing.assert_array_equal(mask, [[0] * 6, [1, 1, 0, 0, 0, 0]])
    assert x.sum() == HOP
    with pytest.raises(ValueError):
        paint(x, mask, np.ones(HOP), 1, 6 * HOP)


def test_mixed_mask_both_voices_and_random_level():
    rng = np.random.default_rng(30)
    x = np.zeros(FRAMES * HOP)
    m = np.zeros((2, FRAMES))
    a = np.ones(32 * HOP)
    with pytest.raises(ValueError):
        ensemble(x, m, a, a, 0, 0, rng)
    ensemble(x, m, a, a, 0, 1, rng)
    assert (m.sum(1) == 32).all()
    assert 0 < (m[0] * m[1]).sum() < 32
    gain = x[np.repeat((m[1] > m[0]), HOP)]
    assert len(gain) and np.all(np.abs(gain) != 1)


def test_enrolment_and_held_out_label():
    rng = np.random.default_rng(31)
    waves = [np.ones(HOP * 30) * v for v in (1, 1, np.nan)]
    labels = np.arange(3)
    for mixed in (True, False):
        b = Batch(waves, labels, labels < 2, 3, mixed)
        x, t = b.draw(rng, 64)
        assert torch.isfinite(x).all() and not t[:, 2].any()
        assert (t.amax(2).sum(1).max().item() == 2) == mixed
        assert t.amax(2).sum(1).min() == 1


def test_width_and_independent_padding():
    torch.set_num_threads(1)
    torch.manual_seed(37)
    net = Listener(3).eval()
    out, frames = net(torch.ones(2, FRAMES * HOP))
    assert out.shape == (2, 3) and frames.shape == (2, 3, FRAMES)
    a = [np.ones(HOP * k) for k in [144, 27, 185, 109, 245]]
    p = predict(net, a)
    np.testing.assert_allclose(p, np.vstack([predict(net, [x]) for x in a]), atol=1e-5)
    assert ((p >= 0) & (p <= 1)).all()


def test_preparation_storage_and_ranking(tmp_path):
    y = prepare(np.random.default_rng(39).normal(size=4800))
    assert len(y) == 2400
    assert np.isclose(np.mean(y * y), 1)
    path = tmp_path / "bank.npz"
    store(path, [y, y[30:]])
    a, b = restore(path)
    np.testing.assert_array_equal(a, y)
    np.testing.assert_array_equal(b, y[30:])
    p = np.array([[0.5, 0.4, 0.2], [0.3, 0.8, 0.7], [0.9, 0.2, 0.3], [0.3, 0.3, 0.9]])
    np.testing.assert_array_equal(quartile(p), [0, 1, 0, 0])
    q = blend(p, p / p.sum(1, keepdims=True))
    np.testing.assert_allclose(q.sum(1), 1)
