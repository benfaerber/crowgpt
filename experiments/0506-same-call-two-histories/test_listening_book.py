import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import listening_book as b  # isort: skip

import io
import json

import numpy as np
import pytest
from PIL import Image


def test_encode_clips_and_preserves_waveform():
    x = np.sin(2 * np.pi * np.arange(b.RATE) * 1234 / b.RATE)
    data, v = b.encode(x)
    read, sr = b.sf.read(io.BytesIO(data))
    assert sr == b.RATE and np.array_equal(read, v)
    assert len(v) == b.LIMIT and max(abs(v)) <= 0.501
    assert v[0] == v[-1] == 0 and np.max(abs(x[110 : b.LIMIT - 110] / 2 - v[110:-110])) < 0.00004
    image = Image.open(io.BytesIO(b.spectrum(v)))
    assert image.format == "WEBP" and image.height == 233
    levels = np.asarray(image.convert("L")).mean(1)[::-1]
    assert abs(levels.argmax() * b.RATE / 1024 - 1234) < 80


def test_no_replacement_for_missing_or_empty_input():
    with pytest.raises(ValueError):
        b.encode(np.zeros(300))
    with pytest.raises(ValueError):
        b.encode(np.array([np.nan] * 300))


def test_equal_weight_for_two_categories():
    def row(x, y):
        return {"choices": [[1, x], [2, y]]}

    assert b.delta([{"rows": [row(-1, 12), row(6, 7)]}, {"rows": [row(0, -1)]}]) == 0.75
    assert b.delta([{"rows": [row(0, -1), row(6, 7)]}, {"rows": [row(0, 5)]}]) == -0.25


def test_json_cannot_terminate_script():
    data = {"voices": ["</script><script>test"]}
    html = b.build(data)
    s = html.split('<script type="application/json" id="dataset">')[1].split("</script>")[0]
    assert "<" not in s and json.loads(s) == data
