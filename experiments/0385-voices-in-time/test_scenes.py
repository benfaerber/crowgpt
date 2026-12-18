import numpy as np
import pytest
import scenes as s
from rooks import Mark
from stream import acoustic


def test_same_features():
    raw = np.random.default_rng(38).integers(-360, -50, (105, 96)).astype(np.int16)
    floor = s.floor_db(raw)
    val = s.encode(raw / 4 - floor, floor)
    np.testing.assert_allclose(val, acoustic(raw), atol=1e-5)


def test_guard_and_endpoints():
    y = np.zeros((30, 2 * s.CATEGORIES))
    s.annotate(y, 3, -10, 4)
    s.annotate(y, 4, 27, 40)
    assert y[:, 3].sum() == 4 and y[:, s.CATEGORIES + 3].sum() == 0
    assert y[:, 4].sum() == 3 and y[:, s.CATEGORIES + 4].sum() == 5
    mask = np.zeros(400, bool)
    mask[[56, 178]] = True
    starts = s.clean_windows(mask)
    assert len(starts) > 0
    for a in starts:
        assert not mask[a - 2 : a + s.LENGTH + 2].any()
    a, b, c = [Mark(t, t + 120000, "Bill", False) for t in (50000, 220000, 360000)]
    assert list(s.isolated([a, b, c], 600000)) == [a]


def test_network_can_be_chunked():
    torch = pytest.importorskip("torch")
    import voice_tracks as v

    torch.set_num_threads(2)
    torch.manual_seed(31)
    net = v.network().eval()
    x = np.random.default_rng(44).normal(size=(418, 192)).astype("f")
    both = [v.infer(net, x, [0, 3, 8], chunk=i) for i in (111, 600)]
    np.testing.assert_allclose(*both, atol=1e-6)
