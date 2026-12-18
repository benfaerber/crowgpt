import numpy as np
from choruses import events, group_graph, paired, participants
from rooks import Group, Mark

G = Group(("Ada", "Bert", "Cy", "Dew"), ("F", "M", "M", "F"), ((0, 1),))


def group(s, t=400000, song=False):
    return Mark(0, t, "Pls", song, "", s)


def test_comment_parser():
    assert participants(G, group("Bert_pb,_Ada")) == (0, 1)
    assert participants(G, group("Bert_pb,_Ada"), "bare") == ()
    assert participants(G, group("Cy,_Ada,_Bert")) == (0, 1, 2)
    assert participants(G, group("Bert,_ada"), "ignore_case") == (0, 1)
    for bad in (
        "Bert,_ada",
        "Bert,_Ada_?",
        "Bert,_Bert",
        "Bert,_Inc",
        "Ada,_calls_to_Bert",
        "Ada_unseen,_Bert",
        "Ada_or_Cy,_Bert",
        "Ada,_Bert,_someone_else",
    ):
        assert not participants(G, group(bad))
    assert not participants(G, group("Bert,_Ada", song=True))


def test_no_imputed_onset_or_link():
    sounds = {
        "20200101": [
            group("Bert,_Ada"),
            Mark(420000, 660000, "Cy", False),
            Mark(950000, 1230000, "Ada", False),
        ]
    }
    n = group_graph(G, sounds)
    assert n[0].trace() == 2 and n[1, 0, 1] == 1 and not n[1, 2, :].any()
    c = paired(G, sounds)
    assert c.describe()["diff"] == -1
    assert c.support.tolist() == [True, False, False, False]
    sounds["20200101"].append(Mark(1000000, 1400000, "Inc", False))
    assert not list(events(G, sounds["20200101"]))[-1].clear
    assert not paired(G, sounds).support.any()


def test_group_weights_and_time():
    sounds = {"20200101": [group("Ada,_Bert,_Cy"), group("Ada,_Bert", 1000001)]}
    assert not group_graph(G, sounds).any()
    assert group_graph(G, sounds, all_spans=True)[1].sum() == 2
    assert group_graph(G, sounds, multiple="every")[1].sum() == 6
    assert np.isclose(group_graph(G, sounds, multiple="split")[1].sum(), 2)
