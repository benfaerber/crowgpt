from segments import Segment, collapse, cut


def test_guard():
    x = {
        "individual": "bird1",
        "channelIndex": "0",
        "onset": "14.9",
        "offset": "15.1",
        "clustername": "unpair",
    }
    assert cut(x, 0, 15) is None and cut(x, 15, 30) is None
    y = dict(x, onset="15")
    assert cut(y, 15, 30) == Segment(0, 100000, "a")
    assert cut(y, 15, 30, strict=True) is None
    assert cut(dict(y, channelIndex="1"), 15, 30) is None
    assert cut(dict(y, channelIndex="2"), 15, 30, combined=True) == cut(y, 15, 30)


def test_join_only_same_voice():
    a = [Segment(0, 20, "a"), Segment(21, 30, "b"), Segment(30, 50, "a")]
    assert collapse(a, 11) == [Segment(0, 50, "a"), a[1]]
    assert collapse(a, 10) == a
