"""Read per-bird vibration annotations. Keep distinct recordings separate."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0410-time-to-evidence")]
import excess_time as et  # isort: skip

import csv
from hashlib import sha256

import numpy as np

ROOT = HERE.parents[1]
DATA = ROOT / "data/research/outside-paired-sensors"
HASHES = {
    "male": "9e800e320f6ac12878d4fe27ef3ceb20b879237177ff7512bec80e8b3707650c",
    "female": "71303fc330debbb08fa6c5a04a30928df9a7b270a52300f386de60d100fd10c9",
}
RATE = 24000
FRAMES = {87: 128883587, 89: 86873987, 93: 51075587}


def to_us(samples):
    return (samples * 1_000_000 + RATE // 2) // RATE


def read():
    parts = {k: [] for k in FRAMES}
    for name, digest in HASHES.items():
        p = DATA / (name + ".csv")
        if sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected annotations in {p}")
        files = {k: [] for k in FRAMES}
        with p.open(newline="") as f:
            for row in csv.DictReader(f):
                k = int(row["file"].split("_")[-2])
                a, b = int(row["onset"]), int(row["duration"])
                assert a >= 0 and b > 0 and a + b <= FRAMES[k] and row["cluster_id"] == "2"
                files[k].append(a)
        for k, onsets in files.items():
            t = to_us(np.sort(np.array(onsets, dtype=np.int64)))
            assert np.all(np.diff(t) > 0)
            parts[k].append(t)
    assert [sum(len(v[i]) for v in parts.values()) for i in (0, 1)] == [2138, 4386]
    return parts


def near(a, b, delta):
    """Does a member of b fall within delta on either side?"""
    return np.searchsorted(b, a - delta) < np.searchsorted(b, a + delta, side="right")


def clean(a, b, method):
    if method == "remove":
        return a[~near(a, b, 50_000)], b[~near(b, a, 50_000)]
    if method == "join":
        return tuple(t[np.r_[True, np.diff(t) >= 100_000]] if len(t) else t for t in (a, b))
    if method != "raw":
        raise ValueError(method)
    return a, b


def streams(records, permutation=0, same=False, shift_s=0, method="raw", lengths=None):
    if lengths is None:
        lengths = {k: to_us(v) for k, v in FRAMES.items()}
    keys = list(records)
    events = []
    for i, k in enumerate(keys):
        j = keys[(i + permutation) % len(keys)]
        cap = min(lengths[k], lengths[j])
        a, b = records[k][0], records[k if same else j][1] + shift_s * 1_000_000
        a, b = clean(a[a < cap], b[(b >= 0) & (b < cap)], method)
        t = np.r_[a, b]
        s = np.r_[np.zeros(len(a), np.int64), np.ones(len(b), np.int64)]
        o = np.argsort(t, kind="stable")
        events.append(np.column_stack([t[o], s[o], np.full(len(t), i, np.int64)]))
    return tuple(np.vstack(events).T.copy())


def score(records, **opts):
    return dict(zip(HASHES, et.detail(*streams(records, **opts)), strict=True))
