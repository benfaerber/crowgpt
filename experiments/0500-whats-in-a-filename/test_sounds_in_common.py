import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sounds_in_common as sic  # isort: skip

B = {("TE", "A"): {1: ["x"], 2: ["y"], 3: ["z", "w"]}}


def test_prior_material():
    a = sic.decode("Te_Stim_4_A_010202020202", B)
    b = sic.decode("Te_Stim_5_A_020202020202", B)
    assert a.start == "x" and set(a.components) == {"x", "y"} and a.complete
    h = sic.Experience()
    h.add("f", a)
    assert h.features("g", b) == (False, True, True, False, True, True, False, False, False)
    h.add("TE_Stim_1", sic.decode("TE_Stim_1", B))
    assert h.features("g", b)[-1]


def test_missing_and_ambiguous():
    x = sic.decode("Te_Stim_8_A_010203010201", B)
    assert x.start == "x" and not x.complete and x.issue == "unresolved"
    y = sic.decode("Te_Stim_8_A_030101010101", B)
    assert not y.start and not y.complete
    z = sic.decode("Te_Stim_8_A_0101_02", B)
    assert not z.complete and z.issue == "nonstandard"
    u = sic.decode("Te_Stim_3_Unknown_11_010203040506", B)
    assert u.pair == ("TE", "Unknown_11")
