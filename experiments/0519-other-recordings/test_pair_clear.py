import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pairs as p  # isort: skip

import numpy as np


def test_selection():
    pw = p.pw
    meta = {k: {"size": 44 + 11 * pw.SR * 12, "channels": 6, "location": 1024} for k in ("q", "a", "x")}
    rows = [(n, 0, t, t + 0.05) for n in meta for t in (0.5, 0.8, 1.0, 10.1)] + [
        ("x", 0, 0.3, 0.4),
        ("a", 1, 0.6, 0.7),
    ]
    z = pw.choose(rows, meta, {"x"}, 2, 0)
    assert z["name"] == "a" and z["count"] == 3
    assert z["time"] == 0.25 and z["first"] == 1024 + 44 + 12 * round(0.25 * pw.SR)
    assert z["bytes"] == pw.SR * 120
    assert pw.stem("rec_allchannels.wav") == pw.stem("REC_annotations.csv")


def test_no_votes():
    z = np.zeros((2, 4))
    a = p.per_bird((z, z, np.ones(2)))
    b = p.per_bird((z[:1] + 1, z[:1], np.zeros(1)))
    t = p.summary([a, b])
    assert a["selective"] == 0.5 and a["n_kept"] == 0
    assert t["coverage"] == 0.5 and t["selective"] == 0.75
    assert t["all"] == t["raw"] == 0.75 and t["n"] == 3
    assert t["above_80"] == 0
