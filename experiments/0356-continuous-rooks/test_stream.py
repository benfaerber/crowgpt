from stream import HOP, SR, acoustic, band_levels, folds, levels_file  # isort: skip

import numpy as np
import soundfile as sf
import torch
from detector import Detector, infer, proposals, supervision
from rooks import Mark


def test_whole_waveform_matches_chunked(tmp_path):
    samples = np.random.default_rng(170).normal(0, 0.03, (HOP * 2050 - 5, 2)).astype("f")
    path = tmp_path / "noise.flac"
    sf.write(path, samples, SR)
    x, _ = sf.read(path, dtype="float32")
    pad = np.pad(x, ((4 * HOP, 4 * HOP + 5), (0, 0)))
    expected = np.rint(band_levels(pad, 2)[4:-4] * 4)
    actual = levels_file(path)
    np.testing.assert_allclose(actual, expected, atol=1)
    assert acoustic(actual).shape == (2050, 192)


def test_inference_boundaries():
    x = np.random.default_rng(65).normal(size=(532, 192)).astype("f")
    model = Detector().eval()
    a = infer(model, x, chunk=130)
    b = infer(model, x, chunk=2048)
    np.testing.assert_allclose(a, b, atol=2e-6)
    np.testing.assert_allclose(a[:, :4].sum(1), 1, atol=1e-6)
    assert next(model.parameters()).device == torch.device("cpu")


def test_proposals():
    p = np.zeros((33, 6))
    p[6:17, 1] = 0.8
    p[28:, 1] = 0.71
    p[:2, 1] = 1
    p[12, 1] = 0.12
    p[11, 5], p[13, 4] = 0.8, 0.86
    a = proposals(p, 655000)
    np.testing.assert_array_equal(a[:, :2], [[120000, 240000], [240000, 340000], [560000, 655000]])
    assert not len(proposals(np.zeros_like(p), 655000))


def test_label_and_date_handling():
    marks = [
        Mark(0, 100000, "a", False),
        Mark(80000, 140000, "b", False),
        Mark(150000, 160000, "Ignore", False),
        Mark(160000, 200000, "c", True),
    ]
    target = supervision(marks, 12)
    np.testing.assert_array_equal(target[:, 0], [1, 1, 1, 1, 2, 1, 1, -100, 3, 3, 0, 0])
    assert folds(["20200203_A", "20200203_B", "20200204", "20220206"]) == {
        "20200203_A": 0,
        "20200203_B": 0,
        "20200204": 1,
        "20220206": 0,
    }
