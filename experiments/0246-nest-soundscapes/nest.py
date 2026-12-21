"""Contiguous decode. All indexing is in samples from the first decoded frame."""

import json
import os
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))

# isort: split
from reviewed import DATA, LENGTH, PASS, SR, B, Run, data, file_path, represent, trained

OUT = DATA / "experiments" / HERE.name
HOP = SR // 10
BATCH = 300
DAYS = ("2019-07-06", "2019-07-07")


def files():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    paths = {}
    prev = trained()
    reviewed_ids = {r["id"] for r in data()[0]}
    rows = db.execute(
        """select id, date, file_path, source,source_ref,raw from recordings where downloaded=1
        and slug='american-crow' and date in (?,?) order by date""",
        DAYS,
    )
    for n, date, p, s, ref, raw in rows:
        if (
            "begging calls from young in a nest"
            not in (json.loads(raw).get("mediaNotes") or "").lower()
        ):
            continue
        assert date not in paths and n not in reviewed_ids and (s, ref) in prev
        paths[date] = file_path(p)
    db.close()
    assert tuple(paths) == DAYS
    return list(paths.values())


def channel(k):
    return OUT / f"day{k}.npy"


def prepare(k, p, stage, base, total):
    path = channel(k)
    meta = OUT / f"day{k}.json"
    with sf.SoundFile(p) as f:
        n = len(f)
        assert f.channels == 2 and f.samplerate == SR
        if path.exists() and meta.exists():
            assert np.load(path, mmap_mode="r").shape == (n,)
            assert json.loads(meta.read_text())["size"] == p.stat().st_size
            return n
        tmp = path.with_suffix(".tmp.npy")
        x = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.float32, shape=(n,))
        i = different = zero = 0
        for block in f.blocks(blocksize=SR * 10, dtype="float32"):
            assert np.isfinite(block).all()
            different += int(np.count_nonzero(block[:, 0] != block[:, 1]))
            x[i : i + len(block)] = block.mean(1)
            zero += int(np.sum(np.all(block == 0, axis=1)))
            i += len(block)
            if (i // SR) % 300 == 0:
                stage.update(base + i, total)
        assert i == n
        x.flush()
        del x
        tmp.replace(path)
        meta.write_text(
            json.dumps(
                {
                    "frames": n,
                    "seconds": n / SR,
                    "channels_differ_at": different,
                    "zeros": zero,
                    "size": p.stat().st_size,
                }
            )
        )
        return n


def chunks(k):
    n = len(np.load(channel(k), mmap_mode="r"))
    count = (n - LENGTH) // HOP + 1
    for a in range(0, count, BATCH):
        yield (k, a, min(count, a + BATCH), OUT / f"d{k}-{a:06d}.npz")


def extract(job):
    k, a, b, path = job
    if path.is_file():
        return
    src = np.load(channel(k), mmap_mode="r")
    pre = min(a * HOP, SR)
    x = src[a * HOP - pre : (b - 1) * HOP + LENGTH]
    y = sosfilt(PASS, x)[pre:]
    x = x[pre:]
    t = np.arange(b - a) * HOP
    e = np.r_[0, np.cumsum(y * y)]
    level = 10 * np.log10(np.maximum(0, e[t + LENGTH] - e[t]) / LENGTH + 1e-14)
    z = np.stack([represent(x[i : i + LENGTH]) for i in t])
    tmp = path.with_suffix(".new.npz")
    np.savez(tmp, level=level, feat=z)
    tmp.replace(path)


def arrays(k):
    for _, a, b, p in chunks(k):
        with np.load(p) as row:
            x = row["feat"]
            db = row["level"]
            assert x.shape == (b - a, 1024) and db.shape == (b - a,)
            assert np.isfinite(x).all() and np.isfinite(db).all()
            yield np.arange(a, b) * HOP / SR, db, x


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    paths = files()
    run = Run("0246 nest soundscapes", ["decode", "encode"])
    with run.stage("decode") as stage:
        total = sum(sf.info(p).frames for p in paths)
        n = 0
        for k, p in enumerate(paths, 1):
            n += prepare(k, p, stage, n, total)
            stage.update(n, total)
    jobs = [j for k in (1, 2) for j in chunks(k)]
    todo = [j for j in jobs if not j[-1].is_file()]
    done = len(jobs) - len(todo)
    with (
        run.stage("encode") as stage,
        ProcessPoolExecutor(5, initializer=B.init) as pool,
    ):
        stage.update(done, len(jobs))
        for i, _ in enumerate(pool.map(extract, todo), done + 1):
            stage.update(i, len(jobs))


if __name__ == "__main__":
    main()
