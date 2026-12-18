"""Separate pairs before measuring new sessions of individually marked calls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0394-two-bird-clocks")]
import bird_trains as bt  # isort: skip

import csv
import hashlib
import io
import zipfile
from dataclasses import dataclass
from itertools import groupby
from types import SimpleNamespace

import numpy as np

DIR = bt.j.c.ROOT.parent / "outside-pair-timing"
CHECK = {
    "annotations.zip": "1500f9d1b4771ffcee94f9e2ad50885b668356f1e2b174b9a0f50edd972a559c",
    "calls.csv": "4ec1ef496243def606d6cc4bcd18f5ed46e19e549caa27ae324ef6f7c5c4f973",
    "birdlist.csv": "a8d134584fa132c853095d827a5ad18fcd602185f23f4a6a694fdf8372401b2b",
}
S = bt.S
GROUP = SimpleNamespace(names=("a", "b"), size=2)


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    name: str
    call: bool = True


def check():
    for key, expected in CHECK.items():
        if hashlib.sha256((DIR / key).read_bytes()).hexdigest() != expected:
            raise ValueError(key)


def long_pair(rows, fs, combined):
    names = sorted({r["channel"] for r in rows if r["segmentType"] == "transmitter-based"})
    assert len(names) == 2
    items = []
    for r in rows:
        if combined and r["segmentType"] == "consolidated" and r["transmitter"] in names:
            assert r["transmitter"] == r["bird"]
            who = r["bird"]
        elif not combined and r["segmentType"] == "transmitter-based" and r["unsure"] == "0":
            who = r["channel"]
        else:
            continue
        start = (int(r["onset"]) - 1) / fs
        end = int(r["offset"]) / fs
        assert 0 <= start < end <= 420
        items.append(Segment(round(S * start), round(S * end), GROUP.names[names.index(who)]))
    return {n.split("_")[0] for n in names}, sorted(items, key=lambda r: r.start)


def cut(row, a, b, combined=False, strict=False):
    t, u = map(float, (row["onset"], row["offset"]))
    if not (a <= t < u <= b):
        return None
    if row["clustername"] not in ("clean", "consolidated") and (
        strict or row["clustername"] != "unpair"
    ):
        return None
    if row["individual"] not in ("bird1", "bird2"):
        return None
    k = int(row["individual"][-1]) - 1
    sensor = int(row["channelIndex"])
    if sensor != k and not (combined and sensor >= 2):
        return None
    return Segment(round((t - a) * S), round((u - a) * S), GROUP.names[k])


def collapse(marks, threshold=100000):
    result = []
    for who in GROUP.names:
        sequence = []
        for m in marks:
            if m.name != who:
                continue
            if sequence and m.start - sequence[-1].end < threshold:
                prev = sequence[-1]
                sequence[-1] = Segment(prev.start, max(prev.end, m.end), who)
            else:
                sequence.append(m)
        result.extend(sequence)
    return sorted(result, key=lambda r: r.start)


def inventory(combined=False, strict=False, fs=24414, merge=False):
    check()
    files = {}
    seen = set()
    reused = []
    with zipfile.ZipFile(DIR / "annotations.zip") as source:
        for i, name in enumerate(sorted(k for k in source.namelist() if k.endswith(".csv"))):
            rows = list(csv.DictReader(io.StringIO(source.read(name).decode())))
            ids, marks = long_pair(rows, fs, combined)
            assert not seen & ids
            seen |= ids
            files[f"long_{i + 1}"] = marks
    with (DIR / "birdlist.csv").open() as src:
        entries = list(csv.DictReader(src))
    with (DIR / "calls.csv").open() as src:
        labels = list(csv.DictReader(src))
    for i, (first, d) in enumerate(groupby(entries, key=lambda r: r["File onset"])):
        pair = list(d)
        a, b = float(first), float(pair[0]["File offset"])
        assert len(pair) == 2 and a == i * 15 and b == a + 15 and float(pair[1]["File offset"]) == b
        names = {p["birdname"] for p in pair}
        label = f"short_{i + 1}"
        if seen & names:
            reused.append(label)
        seen |= names
        rows = sorted(
            [x for m in labels if (x := cut(m, a, b, combined, strict)) is not None],
            key=lambda x: x.start,
        )
        assert len({(m.start, m.name) for m in rows}) == len(rows)
        files[label] = rows
    assert len(files) == 10 and reused == ["short_7"]
    if merge:
        files = {d: collapse(a) for d, a in files.items()}
    return files, reused


def score(files, reused, seed=395):
    rng = np.random.default_rng(seed)
    rows = {}
    runs = []
    n = []
    for tag, marks in files.items():
        x = bt.real(GROUP, {tag: marks})
        report = bt.compact(list(x.values()))
        _, w, m = bt.shuffle(GROUP, marks, rng)
        assert report["n"] == m[0, 0]
        if report["n"]:
            np.testing.assert_allclose(report["gain"], w[0, 0] / m[0, 0])
        rows[tag] = {"marks": len(marks), "reused": tag in reused, **report}
        if tag not in reused:
            runs.append(np.divide(w[0], m[0], out=np.full(w.shape[1], np.nan), where=m[0] > 0))
            n.append(m[0])
    nobs, s = bt.j.combine(np.stack(runs))
    if nobs[0] == 0:
        return {"by_pair": rows, "passes": False}
    vals = np.array(runs)[:, 0]
    all_values = [v["gain"] for v in rows.values() if v["n"]]
    actual = bt.j.c.evidence(vals[np.isfinite(vals)], seed)
    null = bt.null(s[np.isfinite(s)])
    null["coverage"] = float(nobs[1:].mean())
    null["mean_n"] = float(np.sum(n, 0)[1:].mean())
    positive = int((vals > 1e-12).sum())
    ok = (
        actual["n"] >= 6
        and actual["mean"] >= 0.01
        and positive >= 0.6 * actual["n"]
        and actual["p"] <= 0.05
        and null["p"] <= 0.05
    )
    return {
        "by_pair": rows,
        "records": sum(v["marks"] for v in rows.values() if not v["reused"]),
        "n": int(np.sum(n, 0)[0]),
        "estimate": actual,
        "positive": positive,
        "rotation": null,
        "including_repeat": float(np.mean(all_values)),
        "passes": ok,
    }
