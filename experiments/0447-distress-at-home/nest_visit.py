"""Disturbances at jackdaw nest boxes. Compare the last and first adjacent visits."""

import csv
import hashlib
import io
import os
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

SOURCE = DATA / "research" / "outside-jackdaw-partner-distress"
CHECK = {
    "Calls": "00a4fdace970424ec19a6f4d1a239da145babaec39b7bb86df4579c33fa2eda6",
    "LPFP": "144ec0c189e7f77428c1c67bb804a0f1103427b00c10d3e2b3aa425cc37725d1",
    "Whole_video": "e4e96ed6d4d0ee042bf92b7ded5f01cbc73eab0cb4a66c7156ce8579dd0cde73",
}
DURATION = ("BEG_F", "CHATTER_F", "CONTACT_F")
COUNTS = ("BEG_COUNT_F", "CHATTER_COUNT_F", "CONTACT_COUNT_F")
MALE = ("CHATTER_M", "CONTACT_M", "FOOD_M")


def table(name):
    b = (SOURCE / (name + ".csv")).read_bytes()
    if hashlib.sha256(b).hexdigest() != CHECK[name]:
        raise ValueError("Check data tables")
    data = list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    result = {v["BOX_TREATMENT"]: v for v in data}
    assert len(data) == len(result)
    return result


def visit_code(r, whole):
    """A is after, B before, in the two non-control tables."""
    visit = int(r["MALE_VISIT_N"])
    latency = float(r["TOGETHER_LATENCY_POST_PLAYBACK"])
    if r["TREATMENT"] == "A":
        assert visit == 1 and latency > 0
        return "after"
    assert r["TREATMENT"] == "B" and visit == int(whole["M_IN"]) and latency == 0
    return "before"


def read():
    c, v, w = [table(n) for n in CHECK]
    assert len(c) == 60 and len(v) == 66 and set(v) == set(w)
    assert set(c) == {k for k in w if w[k]["MCHATTER_SUM_DUR"] != "NA"}
    change = Counter()
    ids = {}
    rows = {}
    for k, y in v.items():
        z = w[k]
        period = visit_code(y, z)
        change[period] += 1
        assert (
            y["PAIR"] == z["PAIR_ID"] and y["MALE_RETURN_FIRST_POST_PLAYBACK"] == z["MALE_RETURN_FIRST"]
        )
        for col in ("CODE_ID", "YEAR", "TREATMENT", "DATA_TYPE", "VIDEO_STARTS_RAW"):
            assert y[col] == z[col]
        if y["BOX"] != z["BOX"]:
            assert y["BOX"] == z["BOX"] + "_INT"
            change["suffix"] += 1
        if y["DATE"] != z["DATE"]:
            change["date"] += 1
        if k not in c:
            continue
        r = c[k].copy()
        assert r["BOX"] == y["BOX"]
        assert all(
            r[key] == z[key]
            for key in ("DATA_TYPE", "TREATMENT", "MALE_RETURN_FIRST", "VIDEO_STARTS_RAW")
        )
        assert float(r["TIME_TOG"]) == float(y["TIME_TOG"]) > 0
        assert y["FS"] in ("0", "1")
        r.update(shared=int(y["FS"]), male_time=float(y["MALE_IN_TIME"]))
        for field in [*DURATION, *COUNTS, *MALE, "TIME_TOG"]:
            r[field] = float(r[field])
        assert r["TIME_TOG"] <= r["male_time"] + 1e-5
        assert abs(float(r["BEG_COUNT_F_ST"]) - 100 * r["BEG_COUNT_F"] / r["TIME_TOG"]) < 1e-5
        assert all(r[f] >= 0 for f in [*DURATION, *COUNTS, *MALE])
        if max(r[f] for f in DURATION) > r["TIME_TOG"]:
            change["longer_than_visit"] += 1
        key = y["PAIR"]
        attr = (y["CODE_ID"], y["BOX_YEAR"], y["DATA_TYPE"], z["MALE_RETURN_FIRST"])
        assert ids.setdefault(key, attr) == attr
        assert period not in rows.setdefault(key, {})
        rows[key][period] = r
    n = {"train": [], "natural": [], "first": []}
    for key, block in rows.items():
        _, _, kind, arrival = ids[key]
        name = "first" if arrival == "Y" else ("train" if kind == "EXPERIMENT" else "natural")
        n[name].append((block["before"], block["after"]))
    assert [len(g) for g in n.values()] == [16, 6, 8]
    assert len({row["PAIR"] for row in v.values()}) == 33
    return n, dict(change)


def vectors(rows, columns):
    return np.array([[[r[c] for c in columns] for r in seq] for seq in rows], dtype=float)


def scores(x):
    return (x > 1e-10) + 0.5 * (abs(x) <= 1e-10)


def results(x, z):
    w = scores(x)
    avg = scores(z).mean(1)
    ge = int((avg >= w.mean() - 1.0e-10).sum())
    assert abs(avg[0] - w.mean()) < 1.0e-10
    return {
        "pairs": len(w),
        "wins": int(sum(w == 1)),
        "ties": int(sum(w == 0.5)),
        "score": float(w.mean()),
        "at_least": ge,
        "orders": len(z),
        "p": ge / len(z),
        "by_pair": w.tolist(),
    }


def signs(n):
    return np.array(list(product((1.0, -1.0), repeat=n)))


def coef(x):
    scale = np.mean(x**2, axis=0)
    return np.divide(x.mean(0), scale, out=np.zeros(x.shape[1]), where=scale > 0)


def held(train, test):
    pred = test @ coef(train)
    return results(pred, signs(len(pred)) * pred)


def refit(x):
    """The scale is invariant to pair swaps. Refit every signed mean without the test pair."""
    n = len(x)
    s = signs(n)
    m = np.empty((n, n))
    for i in range(n):
        keep = np.arange(n) != i
        scale = np.sum(x[keep] ** 2, axis=0)
        beta = np.divide(x[i], scale, out=np.zeros(x.shape[1]), where=scale > 0)
        m[i] = x @ beta
        m[i, i] = 0.0
    z = (s @ m.T) * s
    pred = np.array([x[i] @ coef(np.delete(x, i, axis=0)) for i in range(n)])
    assert np.allclose(z[0], pred)
    return results(pred, z)


def data(rows):
    d = vectors(rows, DURATION)
    n = vectors(rows, COUNTS)
    male = vectors(rows, MALE)
    t = vectors(rows, ["TIME_TOG"])
    sex = vectors(rows, ["male_time"])
    return {
        "primary": d / t,
        "duration": d,
        "counts": n,
        "rates": n / t,
        "male": male / t,
        "male_raw": male,
        "time": t,
        "visit": d / sex,
        "capped": np.minimum(d / t, 1.0),
        "beg": d[:, :, :1] / t,
        "chatter": d[:, :, 1:2] / t,
        "contact": d[:, :, 2:] / t,
    }


def delta(v):
    return v[:, 1] - v[:, 0]


def summarize(rows):
    t = vectors(rows, ["TIME_TOG"])
    food = vectors(rows, ["shared"])[:, :, 0]
    x = vectors(rows, DURATION) / t
    before_after = -delta(x)[:, 0]
    same = food[:, 0] == food[:, 1]
    follows = delta(food) * (-before_after)

    def tally(d):
        return {
            "pairs": len(d),
            "wins": int(sum(d > 1.0e-10)),
            "ties": int(sum(abs(d) <= 1.0e-10)),
            "score": float(scores(d).mean()) if len(d) else None,
        }

    return {
        "duration_range": [float(t.min()), float(t.max())],
        "mean_share": x.mean(0).tolist(),
        "any": (x > 0).sum(0).tolist(),
        "food": food.sum(0).tolist(),
        "beg_less": tally(before_after),
        "same_food": tally(before_after[same]),
        "beg_more_with_food": tally(follows[~same]),
        "food_toggle": int((~same).sum()),
        "shorter": tally(-delta(t)[:, 0]),
    }


def main(rows):
    mats = {k: data(v) for k, v in rows.items()}
    out = {}
    for key, m in mats["train"].items():
        x = delta(m)
        out[key] = {
            "train": refit(x),
            "calibration": coef(x).tolist(),
            **{name: held(x, delta(mats[name][key])) for name in ("natural", "first")},
        }
    train = mats["train"]["primary"]
    ix = (train > 1).any((1, 2))
    assert ix.sum() == 1
    x = delta(train[~ix])
    out["omit"] = {"train": refit(x), "natural": held(x, delta(mats["natural"]["primary"]))}
    out["duration_anomaly"] = {
        "duration": float(vectors(rows["train"], DURATION)[ix][0, 1, 0]),
        "together": float(vectors(rows["train"], ["TIME_TOG"])[ix][0, 1, 0]),
    }
    out["fixed"] = {k: summarize(v) for k, v in rows.items()}
    out["fixed"]["common"] = summarize(rows["train"] + rows["natural"])
    a, b = out["primary"]["train"], out["primary"]["natural"]
    out["passes"] = a["score"] >= 0.70 and a["p"] <= 0.05 and b["score"] >= 5 / 6
    return out
