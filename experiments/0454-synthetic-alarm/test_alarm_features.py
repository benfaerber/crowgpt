import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alarm_scores as sc  # isort: skip

import json

import numpy as np


def test_ties_and_absolute_classification():
    z = sc.decisions([0, 1, 1], [0.5, 0.5, 0.6])
    assert z["balanced"] == 0.5 and z["tp"] == 2 and z["fp"] == 1 and z["rank"] == 0.75


def test_unseen_area_includes_all_its_elements(monkeypatch):
    rows = []
    for n in [2, 4, 5, 7]:
        for k, c in enumerate(["aerial", "mobbing"]):
            for _ in range(n):
                rows.append({"B": str(n), "C": c, "J": (1 - 2 * k) * n})
    saved = []

    def verify(train, y, w, target):
        assert len(train) + len(target) == len(rows)
        assert not set(train[:, 0]) & set(target[:, 0])
        assert np.isclose(np.sum(w[y]), np.sum(w[~y]))
        saved.append(len(target))
        return np.where(target[:, 0] > 0, 0.8, 0.2)

    monkeypatch.setattr(sc, "fit", verify)
    z = sc.elements(rows, rows, "J")
    assert saved == [4, 8, 10, 14]
    assert z["pairs"]["wins"] == 4 and z["territory"]["tp"] == 4


def test_responses_are_disjoint_by_hybrid_and_listener(monkeypatch):
    at = sc.at
    rows = []
    for area in range(16):
        for name in at.SYNTH:
            rows.append(
                {
                    "D": name,
                    "C": area,
                    "area": area,
                    "x": list(map(int, at.CELLS[name])),
                    "y": int(name == at.AERIAL),
                }
            )
            if name == at.AERIAL:
                rows.extend([rows[-1]] * 3)
            if name == at.MOB:
                rows.append(rows[-1])

    def verify(train, y, w, target):
        assert len(train) == 15 * 11
        if target.shape[1] == 4:
            assert not (train == target).all(axis=1).any()
        return np.array([0.5])

    monkeypatch.setattr(sc, "fit", verify)
    z = sc.predict(rows, "unseen")
    assert z["four"]["overall"]["n"] == 96


def test_contrast_from_saved_rows():
    r = json.loads((sc.at.HERE / "results.json").read_text())
    a = r["playback"]["matched"]
    assert len(a["observations"]) == 16
    assert sum(q[2] > q[3] for q in a["observations"]) == a["aerial_wins"] == 8
    assert sum(q[2] < q[3] for q in a["observations"]) == a["aerial_losses"] == 0
    assert a["matched_accuracy_limit"] == 0.75
    assert r["playback"]["controlled"]["three_flag_limit"] == 0.625
