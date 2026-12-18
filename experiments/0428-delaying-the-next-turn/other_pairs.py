"""Keep individual roles and recording boundaries across three comparisons."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0427-around-the-final-pulse")]
import pulse_edge as pe  # isort: skip

kt = pe.kt
mt = kt.mt
Run = pe.Run
import io
import zipfile
from collections import Counter
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np
from scipy.io import loadmat


@dataclass(frozen=True)
class Record:
    unit: int
    partner: int
    key: int
    session: kt.Session
    pulse_labels: dict | None = None
    over: bool = False


def reassign(rec, shift):
    calls = []
    for c in rec.session.calls:
        if c.who == 2 or not shift:
            calls.append(c)
        elif 0 <= c.start + shift and c.end + shift <= pe.END:
            calls.append(replace(c, start=c.start + shift, end=c.end + shift, first=c.first + shift))
    return replace(rec, session=replace(rec.session, calls=tuple(sorted(calls))))


def family():
    groups, _ = kt.load()
    parents = []
    siblings = []
    for idx, s in enumerate(groups):
        if not s.column:
            continue
        if s.adult >= 0:
            parents.append(Record(s.family * 2 + s.adult, s.family * 2 + s.children[0], idx, s))
        else:
            for child in s.children:
                target = s.family * 2 + child
                swapped = tuple(sorted(replace(a, who=2 if a.who == child else 0) for a in s.calls))
                siblings.append(Record(target, s.family * 2 + 1 - child, idx, replace(s, calls=swapped)))
    return parents, siblings


def session(x, y):
    merged = list(x) + [replace(e, who=0) for e in y]
    return kt.Session(0, 1, 0, (0,), tuple(sorted(merged)))


def events(a, fps):
    if not len(a):
        return []
    t = np.rint(1000 * np.asarray(a, float) / fps).astype(int)
    assert np.all(t[:, 0] >= 0) and np.all(t[:, 1] > t[:, 0])
    freq = Counter(t[:, 0])
    return [
        kt.Event(int(start), int(end), 2, freq[start] == 1 and end <= pe.END, int(end))
        for start, end in t
        if start < pe.END
    ]


def other():
    pairs, _, _, info = mt.read()
    fps = info["clock_hz"]
    records = []
    z = zipfile.ZipFile(mt.DIR / "adult.zip")

    def mat(f):
        return loadmat(io.BytesIO(z.read(f)))

    audit = Counter(paired_recordings=len(pairs), animals=len(mt.people(pairs)))
    for g, name in zip(pairs, mt.files(z, 2)):
        d = mat(name)
        over = any(c.end > 1800 * fps for c in g.calls)
        audit["past_end"] += int(over)
        audit["final_start_before_29_min"] += int(
            bool(g.calls) and max(c.start for c in g.calls) < 1740 * fps
        )
        audit["no_starts"] += int(not g.calls)
        for i, num in enumerate(g.names):
            a = events(d["call_data"][0, i], fps)
            b = events(d["call_data"][0, 1 - i], fps)
            assert [x.start for x in a] == [
                round(c.start * 1000 / fps) for c in g.calls if c.who == num and c.start < 1800 * fps
            ]
            labels = d["all_pulses"][0, i].ravel()
            px = None
            if len(labels) == len(d["call_data"][0, i]):
                px = {c.start: int(p) for c, p in zip(a, labels)}
                audit["aligned_by_length"] += 1
            audit["retained_pair_marks"] += len(a)
            records.append(Record(num, g.names[1 - i], g.number, session(a, b), px, over))
    files = sorted(f for f in z.namelist() if "/one_monkey/" in f and f.endswith("v3.mat"))
    names = {}
    tracks = []
    for f in files:
        key, date = Path(f).name.lower().split("_")[:2]
        number = names.setdefault(key, len(names))
        a = events(mat(f)["call_data"][0, 0], fps)
        audit["solo_calls"] += len(a)
        audit["solo_ambiguous"] += sum(not c.valid for c in a)
        audit["solo_same_channel_overlap"] += sum(t.start < prev.end for prev, t in pairwise(a))
        tracks.append((number, int(date), a))
    audit.update({"solo_animals": len(names), "solo_files": len(tracks)})
    z.close()
    return records, tracks, dict(audit)


def make_solo(tracks):
    for i, (u, d, a) in enumerate(tracks):
        for j, (v, h, b) in enumerate(tracks):
            if u == v or h == d:
                continue
            yield Record(u, v, i * len(tracks) + j, session(a, b))
