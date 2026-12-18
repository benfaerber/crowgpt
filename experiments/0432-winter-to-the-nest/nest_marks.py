import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parent / "0343-voice-check"),
    str(HERE.parent / "0431-two-calls-two-birds"),
]
import rooks as ro  # isort: skip
import relative_id as ri  # isort: skip

ex = ri.cv.ex
voice = ri.cv.voice
Run = ex.Run
DATA = ex.DATA
OUT = DATA / "experiments" / HERE.name

import csv
import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass

SOURCE = DATA / "research" / "outside-nest-calls"
TABLE_HASH = "73d8449290feaaeb42ed649621b686b591634af7e794f100653f4cf989afd88b"


@dataclass(frozen=True)
class Nest:
    stem: str
    name: str
    start: int
    end: int
    channel: int

    @property
    def year(self):
        return int(self.stem[:4])

    @property
    def cohort(self):
        return 2022 if self.year == 2022 else 2020


def filename(stem):
    shared = ro.SOURCE / "audio" / (stem + ".flac")
    if shared.exists():
        return shared
    return SOURCE / "audio" / (stem + ".flac")


def selected():
    (tsv,) = SOURCE.glob("*.tsv")
    assert hashlib.sha256(tsv.read_bytes()).hexdigest() == TABLE_HASH
    with tsv.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert len(rows) == len({(r["file"], r["start"], r["end"]) for r in rows}) == 3417
    counts = Counter()
    nests = defaultdict(list)
    for r in rows:
        stem = Path(r["file"]).stem
        assert Path(r["filename"]).stem == stem
        assert Path(r["file"]).parent.name == r["colony"]
        start, end = ro.clock(r["start"]), ro.clock(r["end"])
        assert 0 <= start < end
        counts[r["colony"]] += 1
        if r["colony"].endswith("_CAPTIVE"):
            name = r["source"]
            if name == "Bussel":
                name = "Bussell"
            assert name not in ro.UNKNOWN
            nests[stem].append(Nest(stem, name, start, end, int(r["channel"])))
    assert sorted(counts.values()) == [224, 341, 486, 938, 1428]
    assert len(nests) == 14 and sum(map(len, nests.values())) == 710
    return {k: sorted(r, key=lambda n: n.start) for k, r in sorted(nests.items())}


def overlapping(nest, events):
    """Match on time alone. Leave caller and behavior completely out of matching."""
    return [
        j
        for j, m in enumerate(events)
        if 100 * (min(m.end, nest.end) - max(m.start, nest.start)) > 45 * (nest.end - nest.start)
    ]


def join(nest, events):
    choices = overlapping(nest, events)
    if not choices:
        return None
    return min(choices, key=lambda j: abs(events[j].start - nest.start) + abs(events[j].end - nest.end))


def align(files, groups, nests):
    match = {}
    disagree = set()
    ambiguous = 0
    delta = []
    birds = defaultdict(set)
    for stem, items in nests.items():
        for row, n in enumerate(items):
            g = groups[n.cohort]
            assert n.name in g.names and g.sex[g.names.index(n.name)] == "Female"
            birds[n.cohort].add(n.name)
            events = files[n.year].get(stem)
            if events is None:
                continue
            ambiguous += len(overlapping(n, events)) > 1
            j = join(n, events)
            assert j is not None and (stem, j) not in match
            m = events[j]
            assert m.call
            match[stem, j] = row
            if n.name != m.name:
                disagree.add((stem, j))
            delta.append((abs(m.start - n.start), abs(m.end - n.end)))
    assert len(match) == 356 and len({stem for stem, j in match}) == 7
    assert [len(birds[k]) for k in (2020, 2022)] == [6, 4]
    audit = {
        "all_nest_rows": 3417,
        "captive": 710,
        "files": len(nests),
        "matched": len(match),
        "multiple_candidates": ambiguous,
        "different_id": len(disagree),
        "identical_times": sum(d == (0, 0) for d in delta),
        "max_error_ms": [max(a) / 1000 for a in zip(*delta)],
        "rows": [
            {
                "i": i,
                "n": len(items),
                "year": items[0].year,
                "shared": stem in files[items[0].year],
                "different_id": sum(s == stem for s, j in disagree),
            }
            for i, (stem, items) in enumerate(nests.items())
        ],
    }
    return match, disagree, audit


def read():
    files, groups = ro.load()
    nests = selected()
    match, disagree, audit = align(files, groups, nests)
    return files, groups, nests, match, disagree, audit
