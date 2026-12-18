"""Extract both channels and matched unmarked controls from named wild calls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0432-winter-to-the-nest"),
    str(HERE.parent / "0354-rook-timing"),
]
import season_score as ss  # isort: skip
import tempo  # isort: skip

sa = ss.sa
nm = sa.nm
ex = sa.ex
Run = nm.Run
OUT = nm.DATA / "experiments" / HERE.name

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf


def design(site):
    rows = tempo.read_wild()[site]
    jobs = []
    for seq in rows:
        (stem,) = {Path(x.file).stem for x in seq}
        assert not (nm.ro.SOURCE / "audio" / (stem + ".flac")).is_file()
        selected = [
            (sa.Sample(stem, m.start, m.end, m.bird, i, "wild"), m.tree)
            for i, m in enumerate(seq)
            if m.tree != "NA"
        ]
        p = nm.filename(stem)
        i = sf.info(p)
        assert i.channels == 2 and i.samplerate == ex.SR and i.subtype == "PCM_16"
        length = round(i.duration * sa.SEC)
        assert all(0 <= x.start < x.end <= length + 20 for x in seq)
        bounds = ex.unmarked(seq, length)
        jobs.append((stem, selected, bounds))
    assert len(jobs) == {"A": 17, "B": 2}[site]
    assert sum(len(v) for _, v, _ in jobs) == {"A": 993, "B": 303}[site]
    return jobs


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def extract(stem, rows, bounds, sha):
    p = OUT / "parts" / f"{stem}-{rows[0][0].row}-{sha}.npz"
    if not p.exists():
        out = []
        with sf.SoundFile(nm.filename(stem)) as tape:
            for m, tree in rows:
                z = sa.describe(tape, m, bounds)
                z["tree"] = tree
                z["alignment"], z["aligned"] = sa.alignment(tape, m, z["channel"])
                out.append(z)
        sa.write(p, sa.pack(out))
    return p


def cache(site):
    return OUT / f"calls-{site}.npz"


def validate(d, site):
    n = len(d["name"])
    assert n == {"A": 993, "B": 303}[site] and len(set(d["sha"])) == n
    assert len(set(d["date"])) == {"A": 11, "B": 2}[site]
    assert len(set(d["name"])) == {"A": 44, "B": 20}[site]
    assert d["centered"].all() and (d["start"] < d["end"]).all()
    trees = {}
    for b, t in zip(d["name"], d["tree"], strict=True):
        assert trees.setdefault(b, t) == t and b != "Inc"
    order = np.lexsort((d["start"], d["stem"]))
    assert np.all(order == np.arange(n))
    return d


def read(site):
    return validate(sa.read_part(cache(site)), site)


def prepare(site):
    job = Run(f"0442 Wild calls {site}", ["sources", "listen", "verify"])
    with job.stage("sources") as st:
        jobs = design(site)
        tasks = []
        hashes = {}
        for i, (stem, samples, bounds) in enumerate(jobs):
            sha = digest(nm.filename(stem))
            hashes[stem] = sha
            for j in range(0, len(samples), 32):
                tasks.append((stem, samples[j : j + 32], bounds, sha))
            st.update(i + 1, len(jobs))
        assert len(set(hashes.values())) == len(jobs)
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT / f"files-{site}.json").write_text(json.dumps(hashes, indent=1) + "\n")
    paths = [None] * len(tasks)
    with job.stage("listen") as st, ProcessPoolExecutor(4, initializer=sa.init) as pool:
        futures = {pool.submit(extract, *t): i for i, t in enumerate(tasks)}
        for i, f in enumerate(as_completed(futures)):
            paths[futures[f]] = f.result()
            st.update(i + 1, len(paths))
    with job.stage("verify"):
        parts = []
        for p, (stem, samples, bounds, sha) in zip(paths, tasks, strict=True):
            d = sa.read_part(p)
            for k in ["stem", "row", "name", "start", "end"]:
                assert d[k].tolist() == [getattr(m, k) for m, _ in samples]
            assert d["tree"].tolist() == [t for _, t in samples]
            parts.append(d)
        d = validate({k: np.concatenate([x[k] for x in parts]) for k in parts[0]}, site)
        if sa.CACHE.exists():
            assert not set(sa.read()["sha"]) & set(d["sha"])
        other = "A" if site == "B" else "B"
        if cache(other).exists():
            assert not set(read(other)["sha"]) & set(d["sha"])
        sa.write(cache(site), d)
        details = ss.audit(d)
        details["named"] = len(d["name"])
        del details["winter"], details["nest"]
        details["gaps"] = len({(s, g) for s, g in zip(d["stem"], d["gap"], strict=True) if g >= 0})
        (HERE / f"audio_{site.lower()}.json").write_text(
            json.dumps(details, indent=1, allow_nan=False) + "\n"
        )
        print(
            site, details["hashes"], details["missing_gaps"], [q["first_peak"] for q in details["audio"]]
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=["A", "B"])
    args = parser.parse_args()
    for site in args.site or "AB":
        prepare(site)
