"""Reconstruct the sample from the annotation and detector tables, without audio."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="",
    OPENBLAS_NUM_THREADS="1",
    OMP_NUM_THREADS="1",
    MKL_NUM_THREADS="1",
    NUMEXPR_NUM_THREADS="1",
)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data")).expanduser()
OUT = DATA / "experiments" / HERE.name
SOURCE = DATA / "research" / "animal-language-starter"
sys.path[:0] = [str(HERE), str(ROOT / "crowgpt" / "src"), str(ROOT / "batgpt")]

import csv
import hashlib
import io
import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

FS = 250_000
WINDOW = FS // 4
DIGEST = {
    "bats/Annotations.csv": "e53558a459c1ed5484ce57b24fb94c2b78fb3988aace6971aa6ade10dc7f3b24",
    "bats/FileInfo.csv": "753529d166f8cbb6f900fa54d3d5122d1e47bae5d6be59669e37f33e4cc1ed34",
    "bat_interactions.csv": "03ef30a88b16ebf3be1be1d2c8f18cd49f22aba0719d2a2384a7cca3a701a865",
}


def read(name):
    buffer = (SOURCE / name).read_bytes()
    if hashlib.sha256(buffer).hexdigest() != DIGEST[name]:
        raise ValueError(f"Unexpected annotation table {name}")
    rows = csv.reader(io.StringIO(buffer.decode()))
    next(rows)
    yield from rows


@dataclass(frozen=True)
class Trial:
    number: int
    caller: int
    receiver: int
    treatment: int
    channel: int
    recorded: str
    folder: str
    filename: str
    lo: int
    hi: int
    spans: tuple
    caller_post: int
    outcome: int

    @property
    def group(self):
        return self.caller, self.receiver, self.treatment, self.channel, self.recorded[:10]

    @property
    def onset(self):
        return self.spans[0][0]

    @property
    def short(self):
        k = self.onset
        return [(a - k, min(b - k, WINDOW)) for a, b in self.spans if a < k + WINDOW]

    @property
    def left(self):
        return self.outcome != 3

    def export(self):
        # Back to the one-based detector coordinates of the extract.
        return list(
            map(
                str,
                [
                    self.number,
                    self.caller,
                    self.receiver,
                    self.treatment,
                    self.channel,
                    self.recorded,
                    self.folder,
                    self.filename,
                    self.onset + 1,
                    " ".join(f"{i}:{j}" for i, j in self.short),
                    sum(j - i for i, j in self.short),
                    {2: "fly", 3: "stay", 4: "crawl"}[self.outcome],
                ],
            )
        )


def reconstruct():
    labels = [tuple(map(int, v)) for v in read("bats/Annotations.csv")]
    counts = Counter(v[0] for v in labels)
    annotation = {r[0]: r for r in labels if counts[r[0]] == 1}
    rows = []
    for k, treatment, name, folder, ch, stamp, *raw in read("bats/FileInfo.csv"):
        number = int(k)
        if number not in annotation:
            continue
        _, a, b, context, pre1, pre2, post1, post2, lo, hi = annotation[number]
        if not (
            a > 0 and b > 0 and a != b and context == 11 and pre1 == pre2 == 2 and post2 in (2, 3, 4)
        ):
            continue
        lo -= 1
        s = [(max(lo, int(i) - 1), min(hi, int(j))) for i, j in zip(raw[::2], raw[1::2], strict=True)]
        active = tuple((i, j) for i, j in s if j > i)
        if not active or active[0][0] + WINDOW > hi:
            continue
        assert all(l[1] <= r[0] for l, r in itertools.pairwise(active))
        rows.append(
            Trial(
                number, a, b, int(treatment), int(ch), stamp, folder, name, lo, hi, active, post1, post2
            )
        )
    if [v.export() for v in rows] != list(read("bat_interactions.csv")):
        raise ValueError("Reconstructed metadata disagree with extract")
    return rows


def matched(data):
    pools = defaultdict(set)
    for r in data:
        pools[r.group].add(r.left)
    return [r for r in data if len(pools[r.group]) == 2]


def sample():
    original = reconstruct()
    rows = matched(original)
    assert len({v.number for v in original}) == len(original) == 5929
    assert len(rows) == 1715 and sum(v.left for v in rows) == 376
    assert len({v.group for v in rows}) == 267 and len({v.group[-1] for v in rows}) == 104
    return rows


def frame(rows):
    keys = sorted({v.group for v in rows})
    day = sorted({g[-1] for g in keys})
    return {
        "number": np.array([v.number for v in rows]),
        "leave": np.array([v.left for v in rows]),
        "outcome": np.array([v.outcome for v in rows]),
        "caller_stay": np.array([v.caller_post == 3 for v in rows]),
        "later_voice": np.array([v.spans[-1][-1] > v.onset + WINDOW for v in rows]),
        "group": np.array([keys.index(v.group) for v in rows]),
        "caller": np.array([g[0] for g in keys]),
        "receiver": np.array([g[1] for g in keys]),
        "day": np.array([day.index(g[-1]) for g in keys]),
        "block": np.repeat(np.arange(5), [len(a) for a in np.array_split(day, 5)])[
            [day.index(g[-1]) for g in keys]
        ],
    }
