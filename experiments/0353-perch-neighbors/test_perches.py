import numpy as np
from perches import contest, maps
from rooks import Group
from trace_scans import ink


def test_maps_keep_status_and_sex():
    g = Group(tuple("ABCDEFGH"), tuple("MFFMFFMM"), ((0, 1), (3, 2), (4, 6, 7)))
    permutations = maps(g)
    assert len(np.unique(permutations, axis=0)) == 4
    for row in permutations:
        assert sorted(row) == list(range(g.size))
        for i, j in enumerate(row):
            assert g.sex[j] == g.sex[i]
            assert {row[k] for k in g.partners.get(i, ())} == set(g.partners.get(j, ()))


def test_exclude_mates_in_neighbor_test():
    g = Group(tuple("ABCDE"), tuple("MFMFF"), ((0, 1), (2, 3)))
    links = np.zeros((5, 5))
    links[0, 1], links[2, 3], links[0, 2], links[1, 3], links[0, 4] = 2, 2, 1, 1, 0.5
    links = links + links.T
    v = contest(g, links)
    assert np.isclose(v(links), 1)
    for i, j, k in zip(v.focal, v.target, v.rival):
        assert not set(g.partners.get(i, ())).intersection([j, k])
    assert np.allclose(np.bincount(v.focal, weights=v.weight), 0.2)
    a = contest(g, links, mates=True, strongest=True)
    assert len(a.focal) == 4
    assert all(a.rival != 4)
    assert a(links) == 1
    assert a(links * 0) == 0.5


def test_neutral_blank():
    np.testing.assert_allclose(ink(np.zeros((1024, 1024)), "Balbo", "Gigi"), 0)
