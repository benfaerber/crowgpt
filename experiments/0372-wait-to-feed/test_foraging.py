import itertools

import numpy as np
from forage import Site, blocks, contrasts, dynamic, join, paired


def code(bird, k, time, season="1"):
    return {
        "Cue": "A",
        "State": "MT",
        "House_code": str(bird),
        "Replicate": "1",
        "Field_Season": season,
        "Exemplar": "1",
        "Stimuli": k,
        "Latency": str(time),
    }


def test_unmatched_missing_and_conflicting_rows():
    x = [code(1, "Wah", 30), code(1, "Wek", 23, "2"), code(2, "Wah", "NA"), code(2, "Wek", 0)]
    assert len(blocks(x)) == 0
    assert len(blocks(x, False)) == 1
    assert not blocks(x + [x[0]], False)


def test_repeated_house_swap_is_joint_and_ties_count_half():
    scores = paired([(("MT", 1), 5, 1), (("MT", 1), 1, 5), (("WA", 2), 2, 1), (("WA", 3), 0, 0)])
    assert scores["out_of"] == 8 and scores["p"] == 0.5
    assert np.isclose(scores["mean"], 2 / 3)


def test_must_match_treatment_and_exemplar_uniquely():
    t = [code(1, k, 40) for k in ("NOGO", "NOPO", "SSHA")]
    p = [
        dict(v, Playback=k, Wah_Total="3", Wek_Total="0")
        for v, k in itertools.product(t, ("Playback", "Post"))
    ]
    assert join(t, p)[1]["complete_blocks"] == 1
    assert join(t + t[:1], p)[1]["complete_blocks"] == 0
    assert join(t, p + p[:1])[1]["complete_blocks"] == 0
    p[1]["Exemplar"] = "2"
    assert join(t, p)[1]["complete_blocks"] == 0


def test_additive_species_and_site_effects_cancel():
    data = []
    for j in range(10):
        vals = np.array([10.0, 22.0, 42.0]) + j
        data.append(Site(j, "V", "MT", 1, vals[:, None], vals))
    assert dynamic(data, transform=False)["mean"] == 0.5
    for j, s in enumerate(data):
        s.counts[:, 0] *= j + 1
        s.seconds = s.counts[:, 0].copy()
    assert dynamic(data, transform=False, formal=True, n=100)["mean"] == 1
    np.testing.assert_array_equal(contrasts(np.array([5, 4, 2])), [1, 3, 2])
