import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as ct  # isort: skip

import hashlib
import os
from collections import Counter

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()


from dataclasses import dataclass

LENGTHS = (1, 3, 8, 13)


def tables():
    (p,) = (DATA / "research" / "outside-fast-alarm").glob("*.xlsx")
    if (
        hashlib.sha256(p.read_bytes()).hexdigest()
        != "7dcc14152838aab3eb4ecb39d034aa9afc7c146cffab66935fd71b3887702cf8"
    ):
        raise ValueError("Verify the five study tables")
    data = ct.sheets(p)
    assert [len(t) for t in data.values()] == [103, 18, 121, 121, 121]
    return [x[1:] for x in data.values()]


@dataclass(frozen=True)
class Trial:
    ex: int
    bird: str
    sex: str
    group: str
    k: int
    order: int
    flee: int
    reaction: int | None = None
    leave: int | None = None
    resume: int | None = None

    @property
    def actor(self):
        return self.group[:3]


def opt(q, k):
    return int(q[k]) if k in q else None


def load():
    out = {}
    sex = {}
    for j, x in enumerate(tables()[2:], 1):
        a = []
        for q in x:
            z = Trial(
                j,
                q["A"],
                q["B"],
                q["C"],
                0 if q["E"] == "CR" else int(q["E"][2:]),
                int(q["D"]),
                int(q["G" if j == 1 else "F"]),
                opt(q, "F") if j == 1 else None,
                opt(q, "H") if j == 1 else None,
                opt(q, "I" if j == 1 else "G"),
            )
            assert z.actor != z.bird and (z.k > 0 or not z.flee)
            assert sex.setdefault(z.bird, z.sex) == z.sex
            assert z.k in (0, *LENGTHS) and z.flee in {0, 1}
            if j == 1:
                assert z.flee == (z.leave is not None)
            a.append(z)
        assert len({z.bird for z in a}) == 24 and len({z.group for z in a}) == 12
        for b in {z.bird for z in a}:
            r = [z for z in a if z.bird == b]
            assert (
                len({z.group for z in r}) == 1
                and len({z.k for z in r}) == 5
                and {z.order for z in r} == set(range(1, 6))
            )
        assert Counter((z.sex, z.group, z.k) for z in a).most_common(1)[0][1] == 1
        out[j] = sorted(a, key=lambda z: (z.group, z.bird, z.k))
    return out


def combine(a, b, ref):
    """Marginal flight A and B with baseline reference for one copy."""
    shift = max(0.0, (b - ref) / (1.0 - ref))
    return {
        "first": a,
        "repeat": b,
        "second_chance": a + (1 - a) * shift,
        "union": 1 - (1 - a) * (1 - b),
        "mean": (a + b) / 2,
        "larger": max(a, b),
        "odds": a * b * (1 - ref) / (a * b * (1 - ref) + (1 - a) * (1 - b) * ref),
        "half": 0.5,
    }


def split(data, group, mode, skip):
    test = [z for z in data[1] if z.group == group and z.k]
    birds = {z.bird for z in test}
    actors = {z.actor for z in test}
    assert len(birds) == 2 and len(actors) == 1 and len(test) == 8
    if mode == "strict":
        birds = actors = birds | actors
    tr = {}
    for j, rows in data.items():
        excluded = {z.bird for z in data[1]} if mode == "unseen" and j != 1 else birds
        tr[j] = [
            z
            for z in rows
            if z.k and z.bird not in excluded and z.actor not in actors and (j, z.group) != skip
        ]
        assert len(tr[j]) and len(tr[j]) % 4 == 0
        assert not {z.bird for z in tr[j]} & excluded and not {z.actor for z in tr[j]} & actors
    return test, tr


def rate(rows, k):
    w = [z.flee for z in rows if z.k == k]
    assert len(w) * 4 == len(rows) and w
    return (sum(w) + 0.5) / (len(w) + 1)


def predict(data, mode="main", skip=None):
    by = []
    for g in sorted({z.group for z in data[1]}):
        test, tr = split(data, g, mode, skip)
        base = rate(tr[3], 1)
        for z in test:
            p = combine(rate(tr[2], z.k), rate(tr[3], z.k), base)
            p["natural"] = rate(tr[1], z.k)
            assert min(p.values()) > 0 and max(p.values()) < 1
            by.append((z, p, [len(t) // 4 for t in tr.values()]))
    return by


def report(by):
    y = np.array([z.flee for z, p, t in by])
    keys = list(by[0][1])
    probs = np.array([[p[k] for k in keys] for z, p, t in by])
    err = (probs - y[:, None]) ** 2
    risk = err.mean(0)
    score = dict(zip(keys, risk.tolist()))
    gains = err - err[:, [keys.index("second_chance")]]

    def grouped(key):
        ids = np.asarray([key(z) for z, _, _ in by])
        return np.array([gains[ids == k].mean(0) for k in np.unique(ids)])

    out = {"trials": len(by), "brier": score}
    for label, f in [
        ("group", lambda z: z.group),
        ("bird", lambda z: z.bird),
        ("actor", lambda z: z.actor),
    ]:
        vals = grouped(f)
        out[label] = {
            "n": len(vals),
            "wins": dict(zip(keys, (vals > 1e-12).sum(0).tolist())),
            "gains": dict(zip(keys, vals.mean(0).tolist())),
        }
    out["passes"] = all(
        score[k] - score["second_chance"] >= 0.01 and out["group"]["wins"][k] > out["group"]["n"] / 2
        for k in ("first", "repeat")
    )
    return out


def tabulate(by):
    out = report(by)
    train = np.array([t for _, _, t in by])
    out["training_range"] = [train.min(0).tolist(), train.max(0).tolist()]
    out["by_length"] = {}
    for k in LENGTHS:
        v = [(q, p) for q, p, _ in by if q.k == k]
        out["by_length"][str(k)] = {
            "flights": sum(q.flee for q, p in v),
            "expected": {j: sum(p[j] for q, p in v) for j in v[0][1]},
        }
    return out


def counts(data):
    out = []
    for x in data.values():
        allby = []
        for k in (0, *LENGTHS):
            a = [z for z in x if z.k == k]
            allby.append(
                {
                    "length": k,
                    "n": len(a),
                    "flights": sum(z.flee for z in a),
                    "response_frames": sorted(z.reaction for z in a if z.reaction is not None),
                    "flight_frames": sorted(z.leave for z in a if z.leave is not None),
                    "by_order": [
                        [sum(z.flee for z in a if z.order == o), sum(z.order == o for z in a)]
                        for o in range(1, 6)
                    ],
                }
            )
        out.append(
            {
                "listeners": len({z.bird for z in x}),
                "sources": len({z.actor for z in x}),
                "also_natural": len({z.bird for z in x} & {z.bird for z in data[1]}),
                "by_length": allby,
            }
        )
    return out


def run():
    data = load()
    out = {"design": counts(data)}
    by = predict(data)
    out["main"] = tabulate(by)
    out["strict"] = tabulate(predict(data, "strict"))
    out["unseen"] = tabulate(predict(data, "unseen"))
    seen = {z.bird for j in (2, 3) for z in data[j]}
    partitions = {
        "male": lambda z: z.sex == "M",
        "female": lambda z: z.sex == "F",
        "other_experiment": lambda z: z.bird in seen,
        "natural_only": lambda z: z.bird not in seen,
        "early": lambda z: z.order <= 2,
        "later": lambda z: z.order >= 3,
        "short": lambda z: z.k < 8,
        "long": lambda z: z.k >= 8,
    }
    out["subsets"] = {k: report([row for row in by if f(row[0])]) for k, f in partitions.items()}
    out["omissions"] = []
    for j in (2, 3):
        for i, g in enumerate(sorted({z.group for z in data[j]})):
            r = report(predict(data, skip=(j, g)))
            out["omissions"].append(
                [j, i, r["brier"]["second_chance"], r["brier"]["first"], r["brier"]["repeat"]]
            )
    return out
