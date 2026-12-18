"""Deadlines for detecting a response before a repeated note."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0460-before-the-alarm")]
import seet_trials as st  # isort: skip
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations

import numpy as np


@dataclass(frozen=True)
class Seen:
    name: str
    place: str
    time: int | None
    flee: int | None
    reaction: int
    track: str
    position: int
    day: int
    distance: float

    @property
    def suspect(self):
        return self.time is not None and self.time < self.distance * 1000 / 343

    @property
    def field_flee(self):
        return self.reaction > 2


def trials():
    rows = st.sheets()[0]
    calls = defaultdict(dict)
    case = {}
    flags = Counter()
    for q in rows:
        name = q["D"].lower()
        assert case.setdefault(q["C"], name) == name
        s = Seen(
            name,
            q["E"].lower(),
            st.ms(q["T"]),
            st.ms(q["U"]),
            st.ORDINAL.index(q["R"]),
            q["H"],
            int(q["O"]),
            int(q["B"]),
            float(q["I"]),
        )
        assert s.distance > 0
        assert (
            (s.flee is not None)
            == s.field_flee
            == (q["S"] == "flee")
            == q["J"].lower().startswith("flee")
        )
        if s.flee is not None:
            assert s.flee >= s.time
        assert q["F"] not in calls[name]
        calls[name][q["F"]] = s
        if s.suspect:
            flags[q["F"]] += 1
    assert len(calls) == len(case) == 24
    keys = {"Aerial 50", "Seet 50", "Aerial 500", "Seet 500", "Rosella"}
    bad = set()
    rel = Counter()
    for name, t in calls.items():
        assert set(t) == keys and sorted(v.position for v in t.values()) == [1, 2, 3, 4, 5]
        assert len({v.place for v in t.values()}) == 1
        if any((a.position - b.position) * (a.day - b.day) < 0 for a, b in combinations(t.values(), 2)):
            bad.add(name)
        for typ in ("Aerial", "Seet"):
            assert t[typ + " 50"].track == t[typ + " 500"].track
            assert all(t[typ + " " + w].time is not None for w in ("50", "500"))
        for i, k in enumerate(sorted(keys - {"Rosella"}, key=lambda k: t[k].position)):
            rel[k, i] += 1
    tracks = {}
    for typ in ("Aerial", "Seet"):
        count = Counter(x[typ + " 500"].track for x in calls.values())
        tracks[typ] = dict(Counter(count.values()))
        assert len(count) == 16
    control = [v["Rosella"] for v in calls.values()]
    return (
        calls,
        bad,
        {
            "suspect": dict(flags),
            "bad_order": len(bad),
            "tracks": tracks,
            "case_variants": len({q["D"] for q in rows}) - len(case),
            "control": dict(Counter(s.reaction for s in control)),
            "control_times": sum(z.time is not None for z in control),
            "order_without_control": {
                k: [rel[k, i] for i in range(4)] for k in sorted(keys - {"Rosella"})
            },
            "territories": len({x.place for x in control}),
        },
    )


def signed(pairs, diff):
    return st.signed([diff(a, b) for a, b in pairs], [a.place for a, b in pairs])


def before(x, deadline):
    return x is not None and x <= deadline


def decide(a, b, deadline, tolerance=0):
    """Positive for the earlier aerial reaction. Censor everything later than the deadline."""
    ok1, ok2 = before(a, deadline), before(b, deadline)
    if not ok1 or not ok2:
        return int(ok1) - int(ok2)
    return 0 if abs(b - a) <= tolerance else b - a


def test(pairs, deadline):
    v = lambda a, b: decide(a.flee, b.flee, deadline)
    reaction = lambda a, b: decide(a.time, b.time, deadline)
    n = [[int(before(s.flee, deadline)) for s in t] for t in pairs]
    return {
        "deadline": deadline,
        "flight": signed(pairs, v),
        "first": signed(pairs, reaction),
        "flights": np.sum(n, axis=0).tolist(),
        "any": signed(pairs, lambda a, b: int(before(a.flee, deadline)) - int(before(b.flee, deadline))),
        "frame_tie": signed(pairs, lambda a, b: decide(a.flee, b.flee, deadline, 20)),
    }


def summary(pairs):
    z = test(pairs, 500)
    z["final"] = signed(pairs, lambda a, b: a.reaction - b.reaction)
    z["cover"] = signed(pairs, lambda a, b: int(a.reaction == 5) - int(b.reaction == 5))
    z["both_fled"] = signed(
        [(a, b) for a, b in pairs if a.flee is not None and b.flee is not None],
        lambda a, b: b.flee - a.flee,
    )
    z["distance"] = signed(pairs, lambda a, b: b.distance - a.distance)
    z["distance_ms_corrected"] = signed(
        pairs,
        lambda a, b: decide(
            None if a.flee is None else a.flee - a.distance * 1000 / 343,
            None if b.flee is None else b.flee - b.distance * 1000 / 343,
            500,
        ),
    )
    return z


def restrict(pairs, mode):
    """Keep the first presentation to each bird ordered by focal number, or reverse it."""
    left = set()
    right = set()
    out = []
    for a, b in pairs:
        if mode != "seet" and a.track in left:
            continue
        if mode != "aerial" and b.track in right:
            continue
        left.add(a.track)
        right.add(b.track)
        out.append((a, b))
    return out


def run_interval(cases, bad, interval):
    pairs = [(t[f"Aerial {interval}"], t[f"Seet {interval}"]) for t in cases]
    sensitivity = {
        "earlier": [(a, b) for a, b in pairs if a.position < b.position],
        "later": [(a, b) for a, b in pairs if a.position > b.position],
        "order_ok": [t for t in pairs if t[0].name not in bad],
        "clean": [(a, b) for a, b in pairs if not a.suspect and not b.suspect and a.name not in bad],
        "closer": [(a, b) for a, b in pairs if a.distance < b.distance],
        "farther": [(a, b) for a, b in pairs if a.distance > b.distance],
    }
    for k in ("aerial", "seet", "both"):
        sensitivity[k] = restrict(pairs, k)
        sensitivity[k + "_reverse"] = restrict(pairs[::-1], k)
    omit = []
    for x in sorted({v.track for p in pairs for v in p}):
        keep = [(a, b) for a, b in pairs if x not in (a.track, b.track)]
        omit.append(test(keep, 500)["flight"]["equal_unit"])
    out = {
        "all": summary(pairs),
        "deadline_250": test(pairs, 250),
        "checks": {k: summary(v) for k, v in sensitivity.items()},
        "omit_one_track": [min(omit), max(omit)],
        "deadlines": [test(pairs, d) for d in range(20, 501, 20)],
        "counts": [dict(Counter(t[j].reaction for t in pairs)) for j in range(2)],
    }
    return out


def stability(cases, typ):
    v = [(t[typ + " 50"], t[typ + " 500"]) for t in cases]
    out = {}
    for key in ("time", "flee"):
        z = []
        for (a, b), (x, y) in combinations(v, 2):
            i, j, k, l = (getattr(u, key) for u in (a, b, x, y))
            if None not in (i, j, k, l):
                z.append(np.sign((i - k) * (j - l)))
        u = np.array(z)
        out[key] = {
            "pairs": len(z),
            "wins": int((u > 0).sum()),
            "ties": int((u == 0).sum()),
            "rank": float(0.5 + 0.5 * u.mean()),
        }
    return out


def run():
    calls, bad, audit = trials()
    rows = st.sheets()[0]
    order = {q["D"].lower(): int(q["C"]) for q in rows}
    cases = [calls[k] for k in sorted(calls, key=order.get)]
    result = {str(t): run_interval(cases, bad, t) for t in (500, 50)}
    result.update(audit=audit, stability={k: stability(cases, k) for k in ("Aerial", "Seet")})
    main = result["500"]["all"]["flight"]
    result["passes"] = bool(main["equal_unit"] >= 0.70 and main["tail"] <= 0.05)
    result["examples"] = [
        [
            [t[k].time, t[k].flee, t[k].reaction, t[k].position]
            for k in ("Aerial 500", "Seet 500", "Aerial 50", "Seet 50")
        ]
        for t in cases
    ]
    return result
