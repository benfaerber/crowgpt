"""Apply the pre-existing one-second rules to individual microphone timestamps."""

import csv
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ("0340-social-timing", "0341-within-five-seconds")]
from phase import Windows
from rooks import DATA, Group, Mark, by_day, clock, features, score

ROOT = DATA / "experiments" / HERE.name
MD5 = {
    "key_gill_ind.csv": "2bf56ff5d951e32731fba5da75622930",
    "gill_rawfile_1ind.csv": "f5ea599749e580f076379b970de5bf6f",
    "gill_rawfile_4ind.csv": "c930375b7e0ef4bd49e76f0c46243a89",
    "gill_rawfile_5ind.csv": "1881b6641c164e328650ca6de81a866c",
    "gill_rawfile_6ind.csv": "f47df943d0b07dd411a661e2122bf5df",
}
SUMMARY = DATA / "research" / "outside-zebra-finch-call-network" / "Gill2015_allinteractions_summary.csv"
DAY = {1: 1, 4: 7, 5: 11, 6: 18}
F, R = "focal.bird(column)", "row.bird"


def name(r):
    return r.split(".")[0]


def relationship(rows):
    ids = sorted({name(r[F]) for r in rows})
    units = set()
    for r in rows:
        a, b = name(r[F]), name(r[R])
        assert a[-1].lower() == r["focal.sex"] and b[-1].lower() == r["row.sex"]
        assert (a[0] == b[0]) == (r["Pairmembers(y/no)"] == "pair")
        if r["Pairmembers(y/no)"] == "pair":
            units.add(tuple(sorted((ids.index(a), ids.index(b)))))
    assert len({k for u in units for k in u}) == 2 * len(units)
    return Group(tuple(ids), tuple(k[-1] for k in ids), tuple(sorted(units)))


def read():
    assert (
        hashlib.sha256(SUMMARY.read_bytes()).hexdigest()
        == "f096316fda62b0c544dc18238927336981fa7d80fb0aaf317e150fbf115a430a"
    )
    with SUMMARY.open() as src:
        rows = list(csv.DictReader(src))
    groups = {t: relationship([r for r in rows if r["Trial"] == t]) for t in ("I", "II", "III")}
    for path, checksum in MD5.items():
        assert hashlib.md5((ROOT / path).read_bytes()).hexdigest() == checksum
    with (ROOT / "key_gill_ind.csv").open() as src:
        key = {r["channel"]: r["individual"] for r in csv.DictReader(src)}
    assert tuple(sorted(key.values())) == groups["II"].names
    files = {}
    for session, day in DAY.items():
        marks = []
        with (ROOT / f"gill_rawfile_{session}ind.csv").open() as src:
            for stamp, length, channel in csv.reader(src):
                assert float(length) == 0
                t = clock(stamp)
                assert 0 <= t <= 14400 * 10**6
                marks.append(Mark(t, t, key[channel], False))
        assert len(set(marks)) == len(marks)
        files[str(day)] = sorted(marks, key=lambda m: m.start)
    return groups, rows, files


def table(g, xy):
    x = np.asarray(xy)
    # Every possible assignment of one female to each recorded male, including the true one.
    ix = [k for k in range(g.size) if g.sex[k] == "F"]
    permutations = np.array(list(itertools.permutations(ix)))
    order = np.tile(np.arange(g.size), (len(permutations), 1))
    order[:, ix] = permutations
    obs, exact = score(g, x), score(g, x, order)
    assert np.allclose(exact.mean(-1), 0.5)
    return {
        "score": obs.tolist(),
        "first_all": score(g, x, match_sex=False, first=True).tolist(),
        "at_least": (exact >= obs[:, None] - 1e-10).sum(-1).tolist(),
        "out_of": len(order),
    }


def from_times(g, days):
    counts = by_day(g, days).sum(0)
    matrices = features(counts)
    w = Windows.build(g, days)
    guarded = features(by_day(g, days, "guard").sum(0))[0]
    out = table(g, [*matrices, guarded, w.excess(w.close)])
    return {**out, "n_calls": int(counts[0].trace()), "per_bird": counts[0].diagonal().tolist()}


def from_summary(g, rows):
    matrix = np.zeros((g.size, g.size))
    for r in rows:
        i, j = g.names.index(name(r[F])), g.names.index(name(r[R]))
        matrix[i, j] += float(r["correlation_value"])
    return table(g, [matrix + matrix.T])


def main():
    groups, rows, files = read()
    times = {
        k: from_times(groups["II"], days)
        for k, days in [
            ("all", files),
            ("later", {d: x for d, x in files.items() if d != "1"}),
            *((k, {k: v}) for k, v in files.items()),
        ]
    }
    other = {t: from_summary(g, [r for r in rows if r["Trial"] == t]) for t, g in groups.items()}
    results = {
        "metrics": ["first", "later", "ratio", "first_without_100ms", "five_second_adjusted"],
        "timestamp_trial": "II",
        "timing": times,
        "summary": other,
    }
    for k, row in times.items():
        print(k, row)
    print("interaction tables", other)
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
