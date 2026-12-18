import quality as q


def event(i, day, category, kind="R", duration=0.8):
    return q.Observation(
        day, "T", day, kind, i, duration, category, -1, False, bool(category), False, False, True, True
    )


def test_stratum_weight_and_days():
    data = [event(k, d, k % 2) for d in range(1, 7) for k in range(d + 1)]
    data.append(event(99, 6, 0, "S"))
    data.append(event(99, 7, 1))
    result = q.summary(data)
    assert result["strata"] == 6 and result["rates"] == [1.0, 0.0]
    assert result["effect"]["p"] == 2 / 64


def test_calipers():
    rows = [event(1, 1, 0), event(2, 1, 1, duration=0.56), event(3, 2, 1)]
    assert q.summary(rows, close=True)["n"] == 0
    assert q.summary(rows)["n"] == 2
    assert q.summary(rows, switch=True)["n"] == 0
