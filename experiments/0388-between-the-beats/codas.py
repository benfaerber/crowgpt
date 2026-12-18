"""Read click groups without linking local speaker indices across bouts."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "crowgpt" / "src")]

import csv
import hashlib
import os
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import pairwise, product

import numpy as np

ROOT = (
    Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
    / "research"
    / "outside-coda-timing"
)
HASHES = {
    "later.csv": "17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856",
    "dialogues.csv": "1856c8bf915cc5ae6f928aaa2036cbbc6ad8840bb6e4f6a96aaeb96953215da2",
}


@dataclass(frozen=True)
class Call:
    t: float
    duration: float
    voice: int
    ici: tuple
    ok: bool = True

    @property
    def n(self):
        return len(self.ici) + 1

    @property
    def end(self):
        return self.t + self.duration


@dataclass(frozen=True)
class Bout:
    day: int
    unit: str
    idx: int
    voices: dict

    @property
    def start(self):
        return min(row[0].t for row in self.voices.values())

    @property
    def length(self):
        return max(row[-1].t for row in self.voices.values()) - self.start

    def __len__(self):
        return sum(map(len, self.voices.values()))


def read(name):
    path = ROOT / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected table {name}")
    with path.open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def signature(r):
    return r["REC"][:6], int(r["Whale"]), tuple(round(float(r[f"ICI{j}"]), 5) for j in range(1, 29))


def clock(r):
    return r["REC"][:6], int(r["Whale"]), round(float(r["TsTo"]), 4), round(float(r["Duration"]), 4)


def validate(rows):
    other = read("dialogues.csv")
    overlap = [
        sum((Counter(map(fn, rows)) & Counter(map(fn, other))).values()) for fn in (signature, clock)
    ]
    original = {r["REC"][:5] for r in other}
    extra = {r["REC"][:5] for r in rows} - original
    assert len(extra) == 1
    after = next(iter(extra))
    # The month field occurs in two formats. Resolve every spelling using
    # the day of year in the tag and verify the day and year independently.
    from datetime import datetime, timedelta

    dates = {}
    for r in rows:
        tag = r["Tag"]
        assert r["REC"].startswith(tag) and len(tag) == 6
        d, m, y = r["Date"].split("-")
        date = datetime(int(y), 1, 1) + timedelta(days=int(tag[2:5]) - 1)
        assert int(d) == date.day and (not m.isnumeric() or int(m) == date.month)
        assert dates.setdefault(tag[:5], date) == date
    assert len(set(dates.values())) == len(dates) == 14 and len(original) == 13
    units = Counter(r["Unit"] for r in rows if r["Tag"][:5] != after)
    largest = units.most_common()[0][0]
    audit = {
        "rows": len(rows),
        "other_rows": len(other),
        "shared_gaps": overlap[0],
        "shared_time_and_duration": overlap[1],
        "days": len(original),
        "tags": len({r["Tag"] for r in rows}),
        "other_days": len(extra),
        "extra_rows": sum(r["Tag"][:5] == after for r in rows),
    }
    return {k: j + 1 for j, k in enumerate(sorted(original, key=dates.get))} | {after: 0}, largest, audit


def load():
    rows = read("later.csv")
    days, largest, audit = validate(rows)
    group = defaultdict(list)
    for r in rows:
        group[r["Tag"], int(r["Bout"])].append(r)
    bad = Counter()
    out = []
    for j, ((tag, _), series) in enumerate(sorted(group.items())):
        units = {r["Unit"] for r in series}
        assert len(units) == 1 and len({r["REC"] for r in series}) == 1
        times = Counter(float(r["TsTo"]) for r in series)
        speakers = defaultdict(list)
        for r in series:
            t, d = float(r["TsTo"]), float(r["Duration"])
            n = int(r["nClicks"])
            all_ici = tuple(float(r[f"ICI{k}"]) for k in range(1, 41))
            x = all_ici[: n - 1]
            ok = True
            if n < 3:
                bad["short"] += 1
                ok = False
            elif len(x) != n - 1 or any(all_ici[n - 1 :]) or min(x) <= 0 or abs(sum(x) - d) > 0.0001:
                bad["intervals"] += 1
                ok = False
            if times[t] > 1:
                bad["tied"] += 1
                ok = False
            v = int(r["Whale"])
            speakers[v].append(Call(t, d, v, x, ok))
        voices = {v: tuple(sorted(x, key=lambda a: a.t)) for v, x in speakers.items()}
        for row in voices.values():
            assert all(a.t < b.t for a, b in pairwise(row))
        out.append(Bout(days[tag[:5]], next(iter(units)), j, voices))
    audit.update(
        bouts=len(out),
        excluded=dict(bad),
        usable=sum(c.ok for b in out for r in b.voices.values() for c in r),
    )
    return out, largest, audit


def valid(a, b, lo=2, hi=8):
    return a.ok and b.ok and lo <= round(b.t - a.t, 6) <= hi


def per_day(day, bout, score):
    """Rows equally within a bout, then bouts equally within each day."""
    data = defaultdict(list)
    for d, i, x in zip(day, bout, score, strict=True):
        data[int(d), int(i)].append(x)
    byday = defaultdict(list)
    for (d, i), xx in sorted(data.items()):
        byday[d].append(np.mean(xx, axis=0))
    return {d: np.mean(x, axis=0) for d, x in sorted(byday.items())}


def evidence(v, seed):
    a = np.asarray(v, float)
    n = len(a)
    if n == 0:
        return {"n": 0}
    y = float(a.mean())
    sign = np.array(list(product([-1, 1], repeat=n)))
    rng = np.random.default_rng(seed)
    z = a[rng.integers(0, n, (20000, n))].mean(1)
    return {
        "n": n,
        "mean": y,
        "days": a.tolist(),
        "ci": np.quantile(z, [0.025, 0.975]).tolist(),
        "p": float(np.mean((sign @ a) / n >= y - 1e-12)),
        "delete_one": ((a.sum() - a) / (n - 1)).tolist() if n > 1 else [],
    }
