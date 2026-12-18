import json

import field_notes as f
import pytest


def test_sources_are_opt_in_and_script_safe():
    f.verify_links({})
    f.verify_links({"test": [["A", "https://example.org/"]]})
    for pair in [
        ("", "https://example.org"),
        ("Example", "javascript:alert()"),
        ("Example", "http://example.org"),
    ]:
        with pytest.raises(ValueError):
            f.verify_links({"test": [list(pair)]})
    raw = {"sample": "</script>1 & 2 < 3"}
    assert "<" not in f.values(raw)
    assert json.loads(f.values(raw)) == raw


def test_jay_contrasts():
    table = f.jay_series()
    s = table["modes"][0]
    hits = [v for block in s["outcomes"] for v in block]
    assert (hits.count(1), hits.count(0.5), hits.count(0)) == (23, 1, 3)
    assert len(set(table["sites"])) == 8
    assert s["mean"] == pytest.approx(85 / 96)


def test_magpie_denominators():
    rows = f.chattering()
    assert sum(row["denominator"] - len(row["times"]) for row in rows) == 19
    data = f.presentations()
    assert [v["n"] for v in data] == [80, 88, 46, 46]
    assert data[2]["comparisons"] == 95
    assert [v["score"] for v in data] == pytest.approx([0.52878, 0.67695, 0.73125, 0.70635], abs=1e-5)


def test_coda_inventory():
    data = f.whales.tables()
    assert sum(q["day"] > 0 for q in data["items"]) == 456
    assert len(data["items"]) == 465
    assert sum(q["near"] for q in data["items"] if q["day"]) == 209
    assert [round(1000 * (s["crossed"] - s["paired"])) for s in data["modes"]] == [102, 98, -4, 44]


def test_finch_horizons_and_controls():
    import numpy as np

    a = f.finch_notes
    rng = np.random.default_rng(379)
    s = rng.integers(0, 2, 600, dtype=np.int8)
    t = np.cumsum(rng.integers(0, 60, len(s)) * 50000)
    g = np.arange(len(s)) // 100
    y = [a.histogram(t, s, g, k) for k in (0, 1)]
    for hi in a.ENDS:
        for lo in (50, 100, hi - 50):
            expected = a.audit.ls.compare(t, s, g, lo=lo / 1000, hi=hi / 1000)
            for v, reference in zip(y, expected, strict=True):
                z = a.recover(v, lo, hi)
                assert z[:2] == (reference["matched"], reference["replies"])
                assert z[2:] == pytest.approx([reference["baseline"], reference["excess"]], abs=1e-9)


def test_finch_session_keys():
    data = f.finch_notes.tables()
    assert len(data) == 15
    assert sum(x["times"][800][0] for r in data for x in r["sides"]) == 81358
    assert len({r["source"] for r in data}) == 8
    m = f.finch_notes.recover
    assert sum(m(r["sides"][r["living"]])[3] > m(r["sides"][1 - r["living"]])[3] for r in data) == 15
    assert (
        sum(
            m(r["sides"][r["living"]], 200, 1000)[3] > m(r["sides"][1 - r["living"]], 200, 1000)[3]
            for r in data
        )
        == 13
    )


def test_all_directions_and_identities():
    q = f.listener_notes.tables()
    assert len(q["old"]) == 21 and len(q["queries"]) == 45
    assert len({r["bird"] for r in q["queries"]}) == 15
    assert [sum(r["ranks"][i] == 1 for r in q["queries"]) for i in [0, 1]] == [9, 0]
    assert len([r for group in q["directions"].values() for r in group]) == 118
    natural = q["directions"]["yoked"]
    assert len(natural) == 15 and sum(r["sides"][r["role"]][3] > 0 for r in natural) == 13
    assert all(r["sides"][1 - r["role"]][3] < 0 for r in natural)


def test_two_replies_and_ties():
    q = f.listener_notes.tables()["paired"]
    comparisons = q["live"]
    assert len({bird for t in comparisons for bird in t["birds"]}) == 14
    assert sum(t["correct"] for t in comparisons) == 414
    assert sum(t["ties"] for t in comparisons) == 107
    assert sum(len(t["delays"]) for t in comparisons) == 807
    assert len(q["both_playbacks"]) == 2
    assert sum(len(t["delays"]) for t in q["both_playbacks"]) == 153
    for kind in q.values():
        for t in kind:
            assert all(len(x) == 14 and sum(x) >= len(t["delays"]) for x in t["all"])
            assert all(100000 <= v <= 800000 for x in t["delays"] for v in x)


def test_matched_parent_rates_and_onsets():
    v = f.primate_notes.tables()
    rows = v["cases"]
    assert len(rows) == 819 and sum(len(c["choices"]) for c in rows) == 10117
    case = rows[9]
    dt, width, gap = case["choices"][0]
    assert dt + width + case["off"] + gap == 0
    assert all(0 <= t < 10000 for c in rows for a in [c["real"], *c["choices"]] for t in a[2:])
    assert [g["animals"] for g in v["groups"]] == [21, 10, 10, 27]
    assert [s["real_n"] for s in v["shifts"]] == [[32952, 884]] * 3


def test_which_bird_stayed():
    q = f.crow_notes.absent()
    assert len(q) == 11 and [r["away"] for r in q].count(1) == 6
    assert all((sum(r["counts"][1]) > sum(r["counts"][0])) == (r["away"] == 1) for r in q)
    rates = f.crow_notes.rivals()
    assert len(rates) == 6 and len({r["set"] for r in rates}) == 4
    assert sum(a > 2 * b for r in rates for a in r["a"] for b in r["b"]) == 5


def test_exchange_is_one_continuous_excerpt():
    import wave
    from base64 import b64decode
    from io import BytesIO

    data = f.crow_notes.exchange(f.crow_notes.tn.ro.load()[0])
    assert len(data["segments"]) == len(data["winter"]) == len(data["nest"]) == 18
    assert sum(data["labels"]) == 9
    for k, right in (("winter", 12), ("nest", 10)):
        assert sum((a > 0) == b for a, b in zip(data[k], data["labels"], strict=True)) == right
    payload = b64decode(data["audio"].split(",")[1])
    with wave.open(BytesIO(payload)) as w:
        assert w.getnframes() / w.getframerate() == data["length"]
    assert 0 < data["segments"][0][0] < data["segments"][-1][1] < data["length"]


def test_two_label_sets_share_the_same_recording():
    import wave
    from base64 import b64decode
    from io import BytesIO

    import numpy as np

    for item, n, kept in zip(f.crow_notes.between(), (5, 9), (3, 5), strict=True):
        assert len(item["labels"]) == n and sum(item["labels"]) == 2 and sum(item["selected"]) == kept

        def samples(uri):
            with wave.open(BytesIO(b64decode(uri.split(",")[1]))) as w:
                assert w.getframerate() == 24000 and w.getnchannels() == 1
                return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")

        full = samples(item["audio"])
        for cut, (a, b) in zip(item["clips"], item["segments"], strict=True):
            x = samples(cut)
            start, end = round(a * 24000), round(b * 24000)
            assert len(x) == end - start
            assert x[0] == x[-1] == 0
            assert np.array_equal(x[120:-120], full[start + 120 : end - 120])
