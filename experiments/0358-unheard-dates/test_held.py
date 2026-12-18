import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from held import archive, dates, save, select  # isort: skip

import numpy as np
import pytest
import soundfile as sf
from detect import process
from detector import Detector
from measurements import Four, group_spans
from rooks import Group, Mark
from stream import SR


def test_all_dates_disjoint():
    files = {
        2020: {"20200101_a": [], "20200101_b": [], "20200102_a": []},
        2021: {"20210201_x": []},
        2022: {"20220401_c": []},
    }
    train = ["20200101_a"]
    new = select(files, train)
    assert new == ["20200102_a", "20220401_c"]
    assert not dates(new) & dates(train)
    with pytest.raises(ValueError):
        select(files, ["20210201_x"])


def test_six_channel_width_and_alignment(tmp_path):
    stem = "20200303"
    path = tmp_path / (stem + ".flac")
    y = np.random.default_rng(81).normal(0, 0.02, size=(SR, 6))
    sf.write(path, y, SR)
    with sf.SoundFile(path) as tape:
        view = Four(tape)
        view.seek(80)
        data = view.read(50, always_2d=True)
        np.testing.assert_allclose(data, y[80:130, :4], atol=1 / 32768)
    event = Mark(51000, 245000, "Pls", False, comment="A, B")
    group = Group(("A", "B"), ("Male", "Female"), ())
    spans, answers = group_spans([stem], tmp_path, {2020: {stem: [event]}}, {2020: group})
    assert spans[stem].tolist() == [[51000, 245000, 1]]
    assert answers["names"].tolist() == [[0, 1]]
    for k in ("levels", "posteriors", "proposals"):
        (tmp_path / k).mkdir()
    assert process(path, tmp_path, [Detector().eval(), Detector().eval()]) == 1
    assert np.load(tmp_path / "posteriors" / (stem + ".npy")).shape == (50, 6)


def test_plain_archives_only(tmp_path):
    path = tmp_path / "plain.npz"
    save(path, {"stem": np.array(["one", "two"])})
    assert archive(path)["stem"].tolist() == ["one", "two"]
    for data in [np.empty(1, dtype=object), np.array([np.nan])]:
        with pytest.raises(ValueError):
            save(path, {"bad": data})
    assert "bad" not in archive(path)
