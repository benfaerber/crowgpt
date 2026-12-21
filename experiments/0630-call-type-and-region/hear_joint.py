"""CPU only. Isolate calls, listen to gaps and embed the complete bout blind."""

import argparse
import contextlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from threadpoolctl import threadpool_limits

from crowgpt.progress import Run
import check_teacher as field
from grid import BATCH, DRAWS, EMBEDDED, TOTAL, batches, ledger, verify
from hear import Listener
from joint import digest

LISTENER = None


def init():
    global LISTENER
    threadpool_limits(limits=1)
    field.init()
    LISTENER = Listener()


def whole_bout(sound):
    """Use the field filters and pooled windows on generated PCM16 too."""
    if not len(sound):
        return np.full(1024, np.nan), np.nan
    pcm = np.clip(np.rint(sound * 32768), -32768, 32767).astype("<i2")
    clip = field.recording(pcm)
    with contextlib.redirect_stdout(field.BIRDNET.DEVNULL):
        clip.read_audio_data()
    # The same forward pass also gives the detector score, without a second
    # inference or selecting bouts by detector confidence.
    results = [LISTENER.embedder._forward(np.asarray(frame, dtype="f4")) for frame in clip.chunks]
    return field.TEACHER.pool([x for x, _ in results]), max(p for _, p in results)


def measure(sound):
    individual = LISTENER.hear(sound)
    whole, bird = whole_bout(sound)
    return (*individual, whole, bird)


def embed(task):
    manifest, job = task
    path = DRAWS / job[0]
    dest = EMBEDDED / path.name
    sha = digest(path)
    if dest.exists():
        with np.load(dest) as f:
            if f["source_hash"].item() == sha and np.array_equal(f["ids"], job[-1]):
                return BATCH
    with np.load(path) as f:
        verify(f, manifest, job)
        ids, wave, lengths = f["ids"], f["audio"], f["lengths"]
    assert len(wave) == lengths.sum()
    found = [measure(y) for y in np.split(wave, np.cumsum(lengths)[:-1])]
    voice, crow, count, gap, gap_crow, whole, bird = zip(*found)
    with dest.with_suffix(".tmp").open("wb") as out:
        np.savez(out, source_hash=sha, ids=ids, samples=lengths, voice=voice, crow=crow,
                 isolated=count, gap=gap, gap_crow=gap_crow, whole=whole, bout_crow=bird)
    dest.with_suffix(".tmp").replace(dest)
    return len(found)


def load():
    data = []
    for key, *_, ids in batches():
        with np.load(EMBEDDED / key) as f:
            assert f["source_hash"].item() == digest(DRAWS / key)
            assert np.array_equal(ids, f["ids"])
            data.append({k: f[k] for k in f.files if k != "source_hash"})
    result = {k: np.concatenate([d[k] for d in data]) for k in data[0]}
    assert np.array_equal(np.sort(result["ids"]), np.arange(TOTAL))
    return result


def main(partial):
    assert "torch" not in sys.modules
    run = Run("0630 generated BirdNET", ["load", "embed"])
    with run.stage("load") as stage:
        manifest = ledger()
        EMBEDDED.mkdir(exist_ok=True)
        tasks = [(manifest, job) for job in batches() if (DRAWS / job[0]).exists()]
        if not tasks or (not partial and len(tasks) * BATCH != TOTAL):
            raise ValueError("not all draws ready")
        stage.say(f"{len(tasks)} complete batches")
    with run.stage("embed") as stage:
        n = 0
        with ProcessPoolExecutor(max_workers=8, initializer=init) as pool:
            for done in pool.map(embed, tasks):
                n += done
                stage.update(n, len(tasks) * BATCH)
                if n % (BATCH * 16) == 0:
                    print(stage.run.state["embed"]["note"], flush=True)
        assert n == len(tasks) * BATCH


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true", help="cache only already completed batches")
    main(parser.parse_args().partial)
