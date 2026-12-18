import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flank as f  # isort: skip

import numpy as np


def study():
    x = np.arange(17)
    c = np.array([1, 1, 0, 2, 2, 0, 0, 0, 1, 1, 0, 2, 2, 0, 0, 0, 0])
    return f.Ledger(
        x * 0, x * 0, x, x < 0, x % 4 == 1, x >= 0, x.copy(), c, c.copy(), x.copy(), x >= 0, x >= 0
    )


def test_probe_has_to_match_one_but_not_both():
    a = study()
    m = f.match(a, width=4)
    assert m.probe.tolist() == [1, 3, 9, 11]
    assert m.sign.tolist() == [1, -1, 1, -1]
    assert f.describe(a, m)["estimate"] == f.describe(a, m)["raw"] == 1
    assert f.pair_weights(a, m, m.weight).tolist() == [0.5, 0.5]


def test_swap_endpoint_changes_all_related_signs():
    a = study()
    m = f.match(a, width=4)
    a.call[[0, 4]] = a.call[[4, 0]]
    changed = f.match(a, width=4)
    assert changed.sign.tolist() == [-1, 1, 1, -1]
    assert np.allclose(changed.weight[:2], -m.weight[:2])


def test_voices_and_probe_rules_apply_to_both_orders():
    a = study()
    a.voice[1] = a.voice[4]
    a.target[11] = True
    a.named[8] = False
    assert f.match(a, width=4).probe.tolist() == [3]
    assert f.match(a, width=4, allow_repeat=True).probe.tolist() == [1, 3]


def test_previous_window_and_parity():
    a = study()
    a.call[5] = 2
    m = f.match(a, width=4, before=True)
    assert m.probe.tolist() == [5]
    assert (m.probe < m.left).all()
    left, right = f.positions(a, 4, 1)
    assert left.tolist() == [1, 3, 9, 11] and right.tolist() == [5, 7, 13, 15]
