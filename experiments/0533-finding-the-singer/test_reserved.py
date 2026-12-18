import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reserved as r  # isort: skip

import numpy as np


def test_frequency_domain():
    gen = np.random.default_rng(533)
    for n in (3073, 3457, 8676):
        x = gen.normal(size=(n, 5))
        p = gen.normal(size=(4, 3)) * 150 + [700, -1200, 440]
        m = r.tr.MICS
        c = gen.uniform(-5, 5, size=5)
        v = r.tr.space(x)["voice"]
        direct = r.independent(x, p, m, c)
        calc = r.tr.lookup(v[None], r.fit.loc(p, m, c)[None], half=2).mean(2)
        assert np.allclose(direct, calc[0], atol=1.0e-12, rtol=0.0)


def test_power():
    rows = [{"id": "a"}, {"id": "b"}]
    z = {"valid": np.array([[True] * 4] * 2), "labels": np.array([1, 2]), "shared": np.array([0.1, 0.2])}
    score = np.array([[0.0, 1.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
    extra = [
        {"id": "a", "both": [[0.5]]},
        {"id": "unknown", "both": [[1.0]]},
        {"id": "b", "both": [[-0.1]]},
    ]
    w = r.power_agreement(rows, z, score, extra)
    assert w["checked"]["n"] == 2 and w["both_high"]["correct"] == 1 and w["unclear"]["correct"] == 0
