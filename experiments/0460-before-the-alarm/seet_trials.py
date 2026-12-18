"""Consolidated outcomes in three wild alarm experiments."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as ct  # isort: skip

import hashlib
import os
from collections import Counter, defaultdict

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

import io
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta

SOURCE = DATA / "research" / "outside-wren-sequences" / "supp.zip"
ORDINAL = ("no response", "glance", "scan", "flee not to cover", "flee to perch", "flee to cover")


def sheets():
    if (
        hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        != "2b42c2b6df43636c73f1299db96fda2f0e4a1cbc4741a6f32f24d531da6392ea"
    ):
        raise ValueError("Check study archive")
    with zipfile.ZipFile(SOURCE) as z:
        (f,) = [q for q in z.namelist() if q.endswith(".xlsx")]
        b = z.read(f)
    if (
        hashlib.sha256(b).hexdigest()
        != "08d8aa179202769ccdb5a7238578c7235fe3de6b7dfc0e890baede9509891b70"
    ):
        raise ValueError("Check study tables")
    x = ct.sheets(io.BytesIO(b))
    assert [k.strip() for k in x] == ["E1 results", "E2 results", "E3 results"]
    return [r[1:] for r in x.values()]


def when(q):
    return date(1899, 12, 30) + timedelta(days=int(q["B"]))


def ms(q):
    if q == "NA":
        return None
    assert int(q) % 20 == 0
    return int(q)


@dataclass(frozen=True)
class Trial:
    exp: int
    bird: str
    territory: str
    sex: str
    day: date
    order: int
    seet: int
    young: int
    scan: float
    reaction: int
    latency: int | None
    raw: str

    @property
    def flee(self):
        return int(self.reaction > 2)

    @property
    def cover(self):
        return int(self.reaction == 5)

    @property
    def date_ok(self):
        return date(2020, 8, 1) <= self.day <= date(2021, 2, 28)


def pair(data):
    out = defaultdict(dict)
    for x in data:
        assert x.seet not in out[x.bird]
        out[x.bird][x.seet] = x
    pairs = []
    for t in out.values():
        a, b = t[0], t[1]
        assert a.bird == b.bird and a.territory == b.territory and a.sex == b.sex
        assert a.young == b.young and {a.order, b.order} == {1, 2}
        pairs.append((a, b))
    return sorted(pairs, key=lambda v: v[0].bird)


def read():
    first, u, v = sheets()
    out = {}
    homes = {}
    sexes = defaultdict(set)
    for x in first:
        bird = x["D"].lower()
        assert homes.setdefault(bird, x["E"].lower()) == x["E"].lower()
        sexes[bird].add(x["N"])
    assert len(homes) == 24
    audit = {}
    for exp, rows, keys in ((2, u, "EFGHIKLMJ"), (3, v, "IHEJOLMPG")):
        trials = []
        for q in rows:
            bird = q["C"].lower()
            g = q["D"].lower()
            assert homes.setdefault(bird, g) == g
            sex, order, label, young, scan, response, flee, lat, raw = (q[k] for k in keys)
            assert label in ("rosella", "seet") and young in ("yes", "no")
            sexes[bird].add(sex)
            x = Trial(
                exp,
                bird,
                g,
                sex,
                when(q),
                int(order),
                int(label == "seet"),
                int(young == "yes"),
                float(scan),
                ORDINAL.index(response),
                ms(lat),
                raw,
            )
            assert x.flee == int(flee == "flee") and 0 <= x.scan <= 1
            trials.append(x)
        assert len(trials) == 60 and len({x.territory for x in trials}) == 18
        assert sum(x.seet and x.order == 1 for x in trials) == 15
        out[exp] = pair(trials)
        audit[str(exp)] = {
            "outside_dates": sum(not x.date_ok for x in trials),
            "order_conflicts": sum((a.day - b.day).days * (a.order - b.order) < 0 for a, b in out[exp]),
            "new_day": sum(a.day != b.day for a, b in out[exp]),
            "missing_latency": sum(x.latency is None for x in trials),
            "field_flight_conflict": sum(
                int(x.raw.lower().startswith("flee")) != x.flee for x in trials
            ),
            "young": sum(b.young for a, b in out[exp]),
            "by_arm": {
                k: dict(Counter(ORDINAL[x.reaction] for x in trials if x.seet == j))
                for j, k in enumerate(("control", "seet"))
            },
        }
    assert len(homes) == 47 and len(set(homes.values())) == 23
    audit["sex_conflict"] = sum(len(v) > 1 for v in sexes.values())
    assert len({q.bird for q, b in out[2]} & {q.bird for q, b in out[3]}) == 21
    return out, audit


def signed(x, units):
    """Positive favors the prediction. Flip whole territories, preserving all their comparisons."""
    values = np.asarray(x)
    if not len(values):
        return {"n": 0}
    signs = np.where(abs(values) < 1e-10, 0, np.sign(values)).astype(int)
    by = defaultdict(list)
    for k, v in zip(units, signs, strict=True):
        by[k].append(int(v))
    import math

    total = math.lcm(*map(len, by.values()))
    group = [sum(seq) * (total // len(seq)) for seq in by.values()]
    counts = Counter({0: 1})
    for k in group:
        next_layer = Counter()
        for a, b in counts.items():
            next_layer[a + k] += b
            next_layer[a - k] += b
        counts = next_layer
    upper = sum(v for k, v in counts.items() if k >= sum(group))
    options = sum(counts.values())
    assert options == 2 ** len(group)
    return {
        "n": len(values),
        "wins": int((signs > 0).sum()),
        "ties": int((signs == 0).sum()),
        "units": len(group),
        "equal_unit": 0.5 + 0.5 * sum(group) / (len(group) * total),
        "equal_bird": 0.5 + 0.5 * float(signs.mean()),
        "at_least": upper,
        "arrangements": options,
        "tail": upper / options,
    }
