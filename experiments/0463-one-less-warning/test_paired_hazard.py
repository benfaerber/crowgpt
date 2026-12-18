import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paired_hazard as ph  # isort: skip

from types import SimpleNamespace

import numpy as np


def test_same_total_disjoint():
    v = ph.binary_joint(np.array([[1, 1, 0, 1], [1, 0, 1, 0]]))
    assert v["shared"] == 0 and v["expected"] == 0.5 and v["disagreements"] == 2
    assert sum(v["cells"].values()) == 2
    assert v["cells"]["1101"] == 1


def test_align_then_contrast():
    def trial(bird, raw):
        return SimpleNamespace(bird=bird, territory="t", raw=raw)

    def row(bird, a, b):
        return trial(bird, a), trial(bird, b)

    t = ph.wide(
        {
            2: [
                row("a", "flee: to cover", "flee not to cover"),
                row("b", "scan", "scan"),
                row("c", "scan", "scan"),
            ],
            3: [row("b", "flee to cover", "scan"), row("a", "scan", "scan")],
        }
    )
    assert len(t) == 2 and all(len({x.bird for x in q}) == 1 for q in t)
    assert ph.measure(t, "field_flee")["difference"] == -0.5
    res = ph.measure(t, "field_cover")
    assert res["extra"]["units"] == 1 and res["extra"]["wins"] == 1
    assert res["extra"]["tail"] == 1
    assert res["totals"] == [1, 0, 1, 0]
