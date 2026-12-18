"""Embed six relative starts and the measured durations for every checked comparison."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "0392-coda-boundaries")]
import boundaries as b  # isort: skip

import json
from itertools import groupby
from operator import itemgetter
from statistics import mean


def event(day, idx, n, x, y):
    line = []
    t = x.when
    for v in (x, y):
        p, q = map(int, v.periods)
        h = int(v.when - t)
        line.append([h - p, h, h + q])
    return {
        "day": day,
        "bout": idx,
        "voices": n,
        "starts": line,
        "length": [list(x.durations), list(y.durations)],
        "near": bool(b.required(x, y) <= b.S),
    }


def mismatch(q, k):
    a, z = q["starts"]
    x, y = [[v[1] - v[0], v[2] - v[1]] for v in (a, z)]
    m, n = [p[:2] for p in q["length"]]
    if k == "silence":
        x, y = ([a[0] - a[1] for a in zip(p, g, strict=True)] for p, g in ((x, m), (y, n)))
    elif k == "sound":
        x, y = m, n
    return [(abs(x[0] - a) + abs(x[1] - z)) / 2e6 for a, z in (y, y[::-1])]


def paired(data, k):
    usable = [x for x in data if k != "allow_1" or x["near"]]
    dates = []
    for day, rows in groupby(usable, key=itemgetter("day")):
        means = []
        for _, g in groupby(rows, key=itemgetter("bout")):
            vals = [mismatch(q, k) for q in g]
            means.append([mean(v) for v in zip(*vals, strict=True)])
        dates.append((day, *[mean(a) for a in zip(*means, strict=True)]))
    return dates


def tables():
    rows = [event(u.day, u.idx, len(u.voices), a, d) for u in b.c.load()[0] for a, d in b.anchors(u)]
    rows.sort(key=lambda q: (q["day"] or 14, q["bout"]))
    ref = json.loads((HERE.parent / "0392-coda-boundaries" / "results.json").read_text())
    report = []
    for k in ("start", "silence", "sound", "allow_1"):
        dates = paired(rows, k)
        item = {j: ref["main"][k][j] for j in ("paired", "crossed", "n", "bouts")}
        item["ci"] = ref["main"][k]["gain"]["ci"]
        for group, times in (("main", dates[:-1]), ("additional", dates[-1:])):
            target = ref[group][k]
            assert target["day_ids"] == [day for day, a, d in times]
            assert (
                max(abs(d - a - e) for (_, a, d), e in zip(times, target["gain"]["days"], strict=True))
                < 1e-10
            )
            assert abs(mean(d - a for _, a, d in times) - target["gain"]["mean"]) < 1e-10
        report.append(item)
    return {"items": rows, "modes": report}
