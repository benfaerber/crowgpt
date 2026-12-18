"""Release anonymous binned timing profiles and checked pairwise decisions locally."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0417-one-call-two-answers"))
import two_answers as study  # isort: skip

from functools import lru_cache

import finch_notes as fn
import numpy as np

l = study.m.l
KEYS = ("main", "reverse")


def histogram(delay):
    h = np.histogram(delay, np.arange(100000, 800001, 50000))[0]
    assert len(h) == 14
    return h.tolist()


def profiles(data):
    return [histogram(data[k]) for k in KEYS]


def pairing(ref, t, session_ix):
    a, b = t.birds
    rr = [ref[a], ref[b]]
    answer = study.single(ref, t, study.response_table(ref), t.both)
    data = {
        "sessions": [session_ix.get(n, -1) for n in (t.original, t.replay)],
        "birds": [a, b],
        "all": [histogram(z) for z in (t.first, t.second)],
        "delays": np.stack([t.first[t.both], t.second[t.both]], axis=1).tolist(),
        "correct": answer["correct"],
        "ties": answer["ties"],
        "assign": [
            float(study.paired(*seq, rr)[0, 1])
            for seq in ((t.first, t.second), (t.first[t.both], t.second[t.both]))
        ],
    }
    assert len(data["delays"]) == answer["n"] and data["sessions"][1] >= 0
    return data


def sustained(index):
    raw = fn.result("0410-time-to-evidence")
    out = {}
    for key, r in raw["sessions"].items():
        k = int(key)
        g = r["group"]
        a = r["measurements"]
        role = r["receiver"]
        if g == "yoked":
            # Use the same random A/B order as the first three exhibits.
            pos = index[k]
            linked = fn.tables()[pos]
            if role != linked["living"]:
                a = a[::-1]
                role = 1 - role
            assert all(x["calls"] == y["calls"] for x, y in zip(a, linked["sides"]))
        values = []
        for v in a:
            flag = v["lower"] > 0 and v["n"] >= 25 and v["blocks"] >= 8
            assert flag == v["positive"]
            values.append([v["n"], v["blocks"], v["excess"], v["lower"]])
        out.setdefault(g, []).append(
            {"sides": values, "role": role, "hours": r["span"] / 60, "replay": index.get(k, -1)}
        )
    for g, rows in out.items():
        expected = raw["whole"][g]
        flags = np.array([[v[3] > 0 and v[0] >= 25 and v[1] >= 8 for v in r["sides"]] for r in rows])
        assert (
            len(rows) == expected["n"]
            and flags.sum() == expected["directions"]
            and flags.all(1).sum() == expected["two"]
        )
    assert sum(map(len, out.values())) == 118
    return out


@lru_cache(maxsize=1)
def tables():
    refs, all_q = l.enroll(l.read())
    q = [row for row in all_q if row.mode in l.PASSIVE]
    sessions = {r["id"]: i for i, r in enumerate(fn.tables())}
    checks = fn.result("0415-which-bird-is-listening")["panels"]["passive"]
    order = []
    for k in KEYS:
        d = l.distances(refs, q, k)
        r = l.score_matrix(d)["rank"][np.arange(len(q)), [t.person for t in q]]
        assert np.all(r == np.rint(r))
        a = l.assess(q, d)
        assert (
            abs(a["wins"] - checks[k]["wins"]) < 1e-12 and a["top1_trials"] == checks[k]["top1_trials"]
        )
        order.append(r.astype(int))
    rows = []
    for j, row in enumerate(q):
        if row.mode == "yoked":
            assert row.person + 1 == fn.tables()[sessions[row.session]]["person"]
        rows.append(
            {
                "mode": row.mode,
                "bird": row.person,
                "ranks": [int(v[j]) for v in order],
                "data": profiles(row.data),
                "replay": sessions.get(row.session, -1),
            }
        )
    trial, extra = study.study()
    report = fn.result("0417-one-call-two-answers")
    pairs = {}
    for name, val in (("live", trial), ("both_playbacks", extra)):
        rows2 = [pairing(refs, t, sessions) for t in val]
        expected = report[name]["main"]
        assert (
            len(rows2) == expected["comparisons"]
            and sum(len(t["delays"]) for t in rows2) == expected["answers"]
        )
        for key in ("correct", "ties"):
            assert sum(t[key] for t in rows2) == expected[key]
        pairs[name] = rows2
    assert [sum(t["assign"][i] for t in pairs["live"]) for i in range(2)] == [13, 12]
    return {
        "old": [profiles(r) for r in refs],
        "queries": rows,
        "paired": pairs,
        "directions": sustained(sessions),
    }
