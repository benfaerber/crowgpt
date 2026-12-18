"""Hold anchors fixed and change the clock or require compatible neighboring offsets."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0388-between-the-beats")]
import codas as c  # isort: skip

from dataclasses import dataclass
from itertools import combinations

import numpy as np

S = 1_000_000


@dataclass(frozen=True)
class Triple:
    when: int
    periods: tuple
    durations: tuple
    clicks: tuple

    def parts(self):
        gaps = np.array(self.periods)
        durations = np.array(self.durations)
        return {
            "start": gaps,
            "silence": gaps - durations[:2],
            "sound": durations[:2],
            "end": gaps + np.diff(durations),
            "centre": gaps + 0.5 * np.diff(durations),
        }


def triples(row):
    for i in range(1, len(row) - 1):
        a, b, d = row[i - 1 : i + 2]
        if not (c.valid(a, b) and c.valid(b, d)):
            continue
        t = np.array([round(v.t * S) for v in (a, b, d)])
        yield Triple(
            t[1],
            tuple(np.diff(t)),
            tuple(round(v.duration * S) for v in (a, b, d)),
            tuple(v.n for v in (a, b, d)),
        )


def required(x, y):
    # max over both sides and all period choices. abs(d) + max |p-q|.
    return abs(y.when - x.when) + max(abs(p - q) for p in x.periods for q in y.periods)


def advantage(p, q):
    paired = np.abs(p - q).mean() / S
    crossed = np.abs(p - q[::-1]).mean() / S
    return np.array([crossed - paired, paired, crossed])


def anchors(bout):
    seq = [list(triples(row)) for row in bout.voices.values()]
    for aa, bb in combinations(seq, 2):
        for x in aa:
            for y in bb:
                if abs(x.when - y.when) <= S:
                    yield x, y


def observations(bouts):
    rows = []
    for b in bouts:
        for x, y in anchors(b):
            a = x.parts()
            z = y.parts()
            valid = min(min(a["silence"]), min(z["silence"])) >= 0
            same = x.clicks[0] == x.clicks[1] and y.clicks[0] == y.clicks[1]
            score = {k: advantage(a[k], z[k]) for k in a}
            rows.append((b.day, b.idx, score, required(x, y), valid, same))
    return rows


def report(data, mode="start", limit=None, only_clean=False, equal=False):
    subset = [
        (d, i, z[mode])
        for d, i, z, g, valid, same in data
        if (not limit or g <= limit) and (not only_clean or valid) and (not equal or same)
    ]
    if not subset:
        return {"n": 0}
    day, bout, y = zip(*subset, strict=True)
    stats = c.per_day(day, bout, y)
    v = np.stack(list(stats.values()))
    return {
        "n": len(y),
        "bouts": len(set(bout)),
        "day_ids": list(stats),
        "gain": c.evidence(v[:, 0], 392),
        "paired": float(v[:, 1].mean()),
        "crossed": float(v[:, 2].mean()),
        "pooled": float(np.mean(y, axis=0)[0]),
    }


def main(rows):
    out = {k: report(rows, k) for k in ("start", "silence", "sound", "end", "centre")}
    out["same_clicks"] = report(rows, equal=True)
    out["nonnegative"] = report(rows, mode="silence", only_clean=True)
    out["negative_gaps"] = sum(int(not valid) for d, i, z, g, valid, same in rows)
    for n in [1, 1.5, 2]:
        out[f"allow_{n}"] = report(rows, limit=n * S)
    return out


def correct(report):
    tests = ["silence", "allow_1"]
    tests.sort(key=lambda name: report[name].get("gain", {}).get("p", 1))
    previous = 0.0
    for i, k in enumerate(tests):
        d = report[k]
        g = d.get("gain", {})
        previous = max(previous, min(1.0, (2 - i) * g.get("p", 1.0)))
        d["holm"] = previous
        d["passes"] = g.get("n", 0) >= 6 and g["ci"][0] > 0 and g["mean"] > 0 and previous <= 0.05
