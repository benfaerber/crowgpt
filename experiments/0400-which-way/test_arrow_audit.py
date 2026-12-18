import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arrow_audit as a  # isort: skip
import numpy as np


def test_recount_matches_the_loop_implementation_with_clock_resets():
    rng = np.random.default_rng(810)
    for _ in range(8):
        n = 1100
        t = np.rint(rng.exponential(1.5, n).cumsum() * 1e6).astype(int)
        s = rng.integers(2, size=n)
        t[5] = t[4]
        s[5] = 1 - s[4]
        g = np.arange(n) // 250
        t -= g * 4_000_000_000
        fast = a.ls.compare(t, s, g)
        independent = a.audit(t, s, g)
        for x, y in zip(fast, independent, strict=True):
            assert x["matched"] == y["matched"]
            assert x["initiations"] == y["initial"]
            np.testing.assert_allclose(x["excess"], y["excess"], rtol=0, atol=1e-12)


def test_clock_and_side_neutrality():
    rng = np.random.default_rng(77)
    t = rng.integers(1, 4_000_000, size=1500).cumsum()
    s = rng.integers(2, size=len(t))
    g = np.zeros_like(s)
    first = a.audit(t, s, g)
    other = a.audit(t + 98765432, 1 - s, g)
    assert first == other[::-1]
    ti, si, gi = a.reversed_clock(*a.reversed_clock(t, s, g))
    np.testing.assert_equal([ti, si, gi], [t, s, g])
    pair = ["alpha", "omega"]
    assert len({tuple(a.codebook(x, pair)) for x in range(34)}) == 2
