"""The test dates are the exact complement of the original calendar."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

sys.path[:0] = [
    str(HERE.parent / k)
    for k in (
        "0356-continuous-rooks",
        "0357-audio-confidence",
        "0361-two-voices",
        "0362-mixture-listener",
        "0363-group-errors",
        "0343-voice-check",
    )
]


import hashlib
import json
import zlib

import numpy as np
import soundfile as sf
from rooks import DATA, load
from stream import SR, roster

OUT = DATA / "experiments" / HERE.name
RAW = OUT / "audio"
MANIFEST_SHA = "cb8cf29d79c3f1176ecc0299135fa14b230b7049eee8cfa35bb41623c11775cd"


def dates(keys):
    return {k[:8] for k in keys}


def select(files, development):
    pool = sorted(s for y in (2020, 2022) for s in files[y])
    if not set(development) <= set(pool):
        raise ValueError("Development manifest includes another source")
    return [s for s in pool if s[:8] not in dates(development)]


def held():
    files, _ = load()
    train = roster()
    stems = select(files, train)
    assert not dates(train) & dates(stems)
    assert len(stems) == 11 and len(dates(stems)) == 10
    body = (OUT / "held.json").read_bytes()
    if hashlib.sha256(body).hexdigest() != MANIFEST_SHA:
        raise ValueError("Check archive member list")
    if sorted("audio/" + k + ".flac" for k in stems) != sorted(m["name"] for m in json.loads(body)):
        raise ValueError("Mismatched calendar")
    return stems


def verify():
    stems = held()
    digests = dict(line.split("  ")[::-1] for line in (OUT / "sha256.txt").read_text().splitlines())
    records = json.loads((OUT / "held.json").read_bytes())
    total = sum(m["size"] for m in records)
    count = 0
    for m in records:
        path = OUT / m["name"]
        h = hashlib.sha256()
        crc = 0
        with path.open("rb") as src:
            while chunk := src.read(4 * 1024**2):
                crc = zlib.crc32(chunk, crc)
                h.update(chunk)
                count += len(chunk)
                yield count, total
        if path.stat().st_size != m["size"] or crc != m["crc"] or h.hexdigest() != digests[m["name"]]:
            raise ValueError("Checksum failed")
        info = sf.info(path)
        if info.samplerate != SR or info.channels not in (2, 4, 6):
            raise ValueError("Unsupported audio format")
    assert count == total and len(stems) == len(digests)


def atomic(path, x):
    tmp = path.with_suffix(".partial.npy")
    np.save(tmp, x, allow_pickle=False)
    tmp.replace(path)


def archive(path):
    with np.load(path, allow_pickle=False) as z:
        return dict(z)


def save(path, data):
    for k, a in data.items():
        if a.dtype.kind == "O" or a.dtype.kind == "f" and not np.isfinite(a).all():
            raise ValueError(k)
    tmp = path.with_suffix(".partial.npz")
    np.savez_compressed(tmp, **data)
    tmp.replace(path)
