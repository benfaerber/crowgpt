"""One blind BirdNET pass for both decoded real and generated six-second bouts."""

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import soxr
from threadpoolctl import threadpool_limits

from crowgpt.progress import Run
from study import HERE, SPLIT, WORK, digest

sys.path.insert(0, str(HERE.parent / "0326-do-neighbours-sound-alike"))
from calls import HOP, SR, CallFinder, Loudness  # noqa: E402

RATE = 24_000
LISTENER = None
WIDTH = 1024


def quiet_frames(y, loudness, calls):
    """0326's floor and 100/200 ms shoulders, one flag per complete 10 ms."""
    quiet = loudness.db[:len(y) // HOP] < loudness.floor + 6
    for call in calls:
        quiet[max(0, call.start - 10):call.stop + 20] = False
    return quiet


def gap(y, loudness, calls):
    """Longest quiet run away from any found burst, at most a 300 ms centre cut.

    Use 0326's floor and 100/200 ms shoulders. Short bouts seldom have
    0326's full second of gaps, so take one intact piece of at least 100 ms.
    """
    quiet = quiet_frames(y, loudness, calls)
    edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0])).reshape(-1, 2)
    if not len(edges):
        return None
    start, end = max(edges, key=lambda r: r[1] - r[0])
    if end - start < 10:
        return None
    length = min(end - start, 30)
    start += (end - start - length) // 2
    return y[start * HOP:(start + length) * HOP]


class Listener:
    def __init__(self):
        if "torch" in sys.modules:
            raise RuntimeError("run BirdNET separately from torch")
        from measure import Embedder

        self.embedder = Embedder()
        self.finder = CallFinder()

    def hear(self, sound):
        if not np.isfinite(sound).all():
            raise ValueError("nonfinite audio")
        empty = np.full(WIDTH, np.nan, dtype="f4")
        if not len(sound):
            return empty, np.nan, 0, empty, np.nan
        y = soxr.resample(sound, RATE, SR)
        loudness = Loudness(y)
        found = self.finder.find(loudness)
        calls = [c for c in found if c.isolated]
        voice, crow = empty, np.nan
        if calls:
            voice, crow = self.embedder.calls(SimpleNamespace(y=y, calls=calls))
        quiet = gap(y, loudness, found)
        bed, bed_crow = (empty, np.nan) if quiet is None else self.embedder.embed(quiet)
        return voice, crow, len(calls), bed, bed_crow


def init():
    global LISTENER
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    threadpool_limits(limits=1)
    LISTENER = Listener()


def embed_batch(job):
    source, dest, expected = job
    fingerprint = digest(source)
    if dest.exists():
        with np.load(dest) as old:
            if old["source_hash"].item() == fingerprint:
                return len(old["ids"])
    with np.load(source) as raw:
        assert expected == raw["split_hash"].item()
        wave, ids, lengths = raw["audio"], raw["ids"], raw["lengths"]
    assert len(ids) == len(lengths) and sum(lengths) == len(wave)
    found = [LISTENER.hear(sound) for sound in np.split(wave, np.cumsum(lengths)[:-1])]
    voices, scores, counts, beds, bed_scores = zip(*found)
    with dest.with_suffix(".tmp").open("wb") as f:
        np.savez(f, ids=ids, lengths=lengths, voice=voices, crow=scores, isolated=counts,
                 gap=beds, gap_crow=bed_scores, source_hash=fingerprint)
    dest.with_suffix(".tmp").replace(dest)
    return len(ids)


def load(kind):
    """Keep input order. Real ids can repeat when one recording has several bouts."""
    batches = []
    for path in sorted((WORK / kind).glob("*.npz")):
        with np.load(WORK / f"heard-{kind}" / path.name) as data:
            assert data["source_hash"].item() == digest(path)
            batches.append({k: data[k] for k in data.files if k != "source_hash"})
    return {key: np.concatenate([b[key] for b in batches]) for key in batches[0]}


def main(kind):
    dest = WORK / f"heard-{kind}"
    dest.mkdir(exist_ok=True)
    expected = digest(SPLIT)
    jobs = [(p, dest / p.name, expected) for p in sorted((WORK / kind).glob("*.npz"))]
    with Run(f"0625 BirdNET {kind}", ["listen"]).stage("listen") as stage:
        if not jobs:
            raise ValueError("no decoded clips")
        stage.update(0, len(jobs))
        total = 0
        with ProcessPoolExecutor(8, initializer=init) as pool:
            for i, n in enumerate(pool.map(embed_batch, jobs), 1):
                total += n
                stage.update(i, len(jobs), extra=f"{total:,} bouts")
        print(total, "bouts processed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["real", "generated", "five", "replication"])
    main(parser.parse_args().kind)
