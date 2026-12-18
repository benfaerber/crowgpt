"""Verify frame clocks and subject order on dyads and trios."""

import csv
import io
import itertools
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.io import loadmat

HERE = Path(__file__).resolve().parent
DIR = HERE.parents[1] / "data/research/outside-primate-timing"
ZIP_DIGEST = "cee6f11d0a01ad041945635a0acdec18b8d56f66d1d63b3dcb6febbbfeb88fe9"


@dataclass(frozen=True, order=True)
class Call:
    start: int
    end: int
    who: int


@dataclass(frozen=True)
class Group:
    number: int
    date: int
    names: tuple
    calls: tuple
    repaired: bool = False


def frames(array, earlier=None):
    """Only reverse endpoints in the presence of an exact prior label."""
    a = array.astype(np.int64)
    assert np.all(a == array) and np.all(a > 0)
    if not len(a):
        return a, 0
    assert a.shape[1] == 2
    repairs = 0
    for i, (start, end) in enumerate(a):
        if start >= end:
            if start == end or earlier is None or not np.any(np.all(earlier == [end, start], axis=1)):
                raise ValueError("Unresolved interval")
            a[i] = [end, start]
            repairs += 1
    assert np.all(a[1:, 0] >= a[:-1, 1])
    return a, repairs


def files(z, num):
    tag, pattern = {
        2: ("/two_monkey/", "/call_data_v2.mat"),
        3: ("/three_monkey/", "_call_data_v2cleaned.mat"),
    }[num]
    return sorted(n for n in z.namelist() if tag in n and n.endswith(pattern))


def name_date(path, num):
    key = path.lower().split("/")[-2 if num == 2 else -1].split("_")
    date = key[num].removesuffix("ttl")
    assert re.fullmatch(r"20\d{6}", date) and len(set(key[:num])) == num
    return key[:num], int(date)


def load_groups(z, num, numbers):
    result = []
    for index, path in enumerate(files(z, num), 1):
        names, date = name_date(path, num)
        ids = tuple(numbers[k] for k in names)
        data = loadmat(io.BytesIO(z.read(path)))["call_data"][0]
        assert len(data) == num
        nrep = 0
        rows = []
        for j, (animal, seq) in enumerate(zip(ids, data)):
            earlier = None
            if len(seq) and np.any(seq[:, 1] <= seq[:, 0]) and num == 3:
                old = path.replace("v2cleaned.mat", "v1.mat")
                earlier = loadmat(io.BytesIO(z.read(old)))["call_data"][0][j]
            fixed, n = frames(seq, earlier)
            nrep += n
            rows.extend(Call(int(t), int(u), animal) for t, u in fixed)
        result.append(Group(index, date, ids, tuple(sorted(rows)), bool(nrep)))
        assert nrep <= 1
    return result


def check_features(rows, pairs, fps):
    wanted = Counter()
    for r in rows:
        start = float(r[3]) * fps
        duration = float(r[8]) * fps
        assert max(abs(v - round(v)) for v in (start, duration)) < 0.0001
        wanted[(int(r[0]), int(r[1]), int(r[2]), round(start), round(duration))] += 1
    actual = Counter()
    for g in pairs:
        for c in g.calls:
            other = g.names[1 - g.names.index(c.who)]
            actual[g.number, other, c.who, c.start, c.end - c.start] += 1
    if actual != wanted:
        raise ValueError(f"Failed to verify {sum((wanted - actual).values())} rows")
    return sum(actual.values())


def people(groups):
    return {b for s in groups for b in s.names}


def audit(groups):
    times = [c for s in groups for c in s.calls]
    age = [s.date for s in groups]
    return {
        "groups": len(groups),
        "dates": len(set(age)),
        "date_bounds": [min(age), max(age)],
        "listed": len(people(groups)),
        "with_starts": len({c.who for c in times}),
        "empty_tracks": sum(len(s.names) - len({c.who for c in s.calls}) for s in groups),
        "empty_files": sum(not s.calls for s in groups),
        "calls": len(times),
        "repairs": sum(s.repaired for s in groups),
    }


def read():
    p = DIR / "adult.zip"
    assert sha256(p.read_bytes()).hexdigest() == ZIP_DIGEST
    with zipfile.ZipFile(p) as z:

        def metadata(name):
            return z.read(next(n for n in z.namelist() if n.endswith("/metadata/" + name)))

        def rows(name):
            return list(csv.reader(io.StringIO(metadata(name).decode("utf-8-sig"))))[1:]

        fps = float(loadmat(io.BytesIO(metadata("fps.mat")))["fps"].item())
        assert abs(fps - float(metadata("fps.txt"))) < 0.00005
        numbers = {name.strip("'").lower(): int(k) for k, name in rows("monkey_list.csv")}
        sex = {int(k): int(v) for k, v in rows("monkey_sex.csv")}
        for path in files(z, 3):
            for name in name_date(path, 3)[0]:
                numbers.setdefault(name, len(numbers) + 1)
        pairs = load_groups(z, 2, numbers)
        trios = load_groups(z, 3, numbers)
        checked = check_features(rows("Fig_2_features.csv"), pairs, fps)
    assert len(pairs) == 107 and len(trios) == 25 and checked == 11450
    assert sum(len(x.calls) for x in trios) == 3830 and sum(x.repaired for x in trios) == 1
    assert max(x.date for x in pairs) < min(x.date for x in trios)
    info = {
        "clock_hz": fps,
        "pairs": audit(pairs),
        "trios": audit(trios),
        "common": len(people(pairs) & people(trios)),
        "checked": checked,
    }
    return pairs, trios, sex, info


def adjacent(s, fps, maximum=7):
    """Unique consecutive starts by different callers. Opener cannot overlap a prior call."""
    rows = s.calls
    last = 0
    for i, (a, b) in enumerate(itertools.pairwise(rows)):
        if (
            a.start >= last
            and b.who != a.who
            and 0 <= b.start - a.end <= maximum * fps
            and (i + 2 >= len(rows) or b.start != rows[i + 2].start)
        ):
            yield a, b, b.start - a.end
        last = max(last, a.end)
