import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acoustic_key as ak  # isort: skip

from struct import pack

import literal_spectra as lit
import numpy as np
import pytest


def test_shift_explicit():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(1, 350, 196))
    b = np.roll(a, 6, axis=1)
    aa = np.pad(a[0], ((10, 10), (0, 0)))
    bb = np.pad(b[0], ((10, 10), (0, 0)))
    best = max(np.corrcoef(aa.ravel(), np.roll(bb, i, axis=0).ravel())[0, 1] for i in range(-10, 11))
    assert best > 0.95 and np.isclose(best, ak.similarities(a, b)[0, 0])


def test_rank_and_ties():
    t = ak.score(
        np.array([[1.0, 0, 1.0], [3, 1, 2]]), np.arange(1, 4), np.tile([1, 2, 3, 1, 2, 3], (2, 1))
    )
    assert np.allclose(t[:, 0], [0.5, 1.0])
    assert np.allclose(t[:, 3], t[:, 0])
    assert np.allclose(t[:, -1], [0.0, 1.0])


def test_buffers():
    # Two bytearray literals and one filename, as bytes for the opcode reader.
    # The data never go through an object loader.
    data = np.ones((196, 350), dtype="<f8").tobytes()
    buf = b"\x96" + pack("<Q", len(data)) + data
    tail = b"\x8c\x05x.wav."
    assert np.all(lit.literal(buf * 2 + tail, 1)["x"] == 1)
    with pytest.raises(ValueError):
        lit.literal(buf + tail, 1)


def test_index_guard():
    assert ak.token("Te_Stim_2_voice_091302040723") == (("TE", "voice"), [9, 13, 2, 4, 7, 23])
    with pytest.raises(ValueError):
        ak.token("Th_Stim_1_voice_01")
