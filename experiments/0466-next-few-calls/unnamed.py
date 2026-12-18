"""Add marks without a name. No test events are dropped to build the sequence."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0443-new-or-returning")]
import is_known as ik  # isort: skip
import numpy as np

wa = ik.wa
sa = wa.sa
mn = ik.mn
OUT = wa.nm.DATA / "experiments" / HERE.name
UNKNOWN = "Inc"

import json
from concurrent.futures import ProcessPoolExecutor

import soundfile as sf


def design(s):
    entries = wa.tempo.read_wild()[s]
    sources = json.loads((wa.OUT / f"files-{s}.json").read_text())
    for seq in entries:
        (stem,) = {Path(q.file).stem for q in seq}
        sound = wa.nm.filename(stem)
        assert wa.digest(sound) == sources[stem]
        limit = round(sf.info(sound).duration * sa.SEC)
        bounds = wa.ex.unmarked(seq, limit)
        calls = [
            sa.Sample(stem, m.start, m.end, UNKNOWN, j, "wild")
            for j, m in enumerate(seq)
            if m.tree == "NA"
        ]
        assert all((m.tree == "NA") == (m.bird == UNKNOWN) for m in seq)
        for start in range(0, len(calls), 24):
            yield stem, calls[start : start + 24], bounds


def extra(job):
    stem, rows, bounds = job
    p = OUT / "parts" / f"{stem}-{rows[0].row}.npz"
    if not p.exists():
        with sf.SoundFile(wa.nm.filename(stem)) as f:
            z = [sa.describe(f, m, bounds) for m in rows]
        sa.write(p, sa.pack(z))
    a = sa.read_part(p)
    for k in ("stem", "row", "name", "start", "end"):
        assert list(a[k]) == [getattr(row, k) for row in rows]
    return p


def all_marks(s):
    a = wa.read(s)
    b = sa.read_part(OUT / f"extras-{s}.npz")
    d = {k: np.concatenate([a[k], b[k]]) for k in b}
    assert (b["name"] == UNKNOWN).all() and (d["gap"] >= 0).all()
    ix = np.lexsort((d["start"], d["stem"]))
    d = {k: v[ix] for k, v in d.items()}
    rows = [
        (Path(q.file).stem, i, q.bird, q.start, q.end)
        for seq in wa.tempo.read_wild()[s]
        for i, q in enumerate(seq)
    ]
    expected = sorted(rows)
    assert len(ix) == len(set(d["sha"])) == len(rows) == {"A": 1428, "B": 341}[s]
    for k, v in zip(("stem", "row", "name", "start", "end"), zip(*expected), strict=True):
        assert d[k].tolist() == list(v)
    return d


def main():
    job = wa.Run("0466 Include unnamed calls", ["check", "extract", "verify"])
    with job.stage("check"):
        jobs = [(s, t) for s in "AB" for t in design(s)]
    out = {s: [] for s in "AB"}
    with job.stage("extract") as st, ProcessPoolExecutor(4, initializer=sa.init) as pool:
        for i, (p, (s, _)) in enumerate(zip(pool.map(extra, [t for s, t in jobs]), jobs, strict=True)):
            out[s].append(sa.read_part(p))
            st.update(i + 1, len(jobs))
    with job.stage("verify"):
        ids = set()
        for s, group in out.items():
            sa.write(
                OUT / f"extras-{s}.npz", {k: np.concatenate([x[k] for x in group]) for k in group[0]}
            )
            d = all_marks(s)
            assert not ids.intersection(d["sha"])
            ids.update(d["sha"])
            print(s, len(d["row"]), np.sum(d["name"] == UNKNOWN))


if __name__ == "__main__":
    main()
