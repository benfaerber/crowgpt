"""Supplementary California cross-check using the field head and ffmpeg in memory."""

import contextlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from threadpoolctl import threadpool_limits

from crowgpt.progress import Run
from crowgpt.region import SPECIES, Regions
from cawdex import single
from joint import BOUTS, HEAD, HERE, PILOT_FEATURES, PLACES, ROOT, TYPES, digest, write

SHARD = BIRDNET = TEACHER = None


def init():
    global SHARD, BIRDNET, TEACHER
    threadpool_limits(limits=1)
    sys.path.insert(0, str(ROOT))
    from analyzer import birdnet

    BIRDNET = birdnet
    TEACHER = BIRDNET.HEADS.for_species("American Crow")
    assert TEACHER.path.resolve() == HEAD.resolve() and tuple(TEACHER.classes) == TYPES[:-1]
    SHARD = np.memmap(BOUTS / f"{SPECIES}.i16", mode="r", dtype="<i2")


def recording(pcm16):
    from birdnetlib import RecordingBuffer

    # Use the field filter, resampling and PCM16 quantisation, without temp recordings.
    pcm = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-threads", "1",
         "-filter_threads", "1", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0",
         "-af", "highpass=f=300,highpass=f=300", "-ac", "1", "-ar", "48000",
         "-threads", "1", "-f", "s16le", "pipe:1"],
        input=pcm16.tobytes(), stdout=subprocess.PIPE, check=True, timeout=30,
    ).stdout
    signal = np.frombuffer(pcm, dtype="<i2").astype("f4") / 32768
    # Birdnetlib discards a fragment below 1.5 s. Apply the same first-window
    # exception as in the training labels. Later fragments follow its usual rule.
    if len(signal) < 72000:
        signal = np.pad(signal, (0, 72000 - len(signal)))
    return RecordingBuffer(BIRDNET.ANALYZER, signal, 48000)


def embeddings(span):
    start, n = span
    clip = recording(SHARD[start:start + n])
    with contextlib.redirect_stdout(BIRDNET.DEVNULL):
        clip.extract_embeddings()
    return [row["embeddings"] for row in clip.embeddings]


def measure(span):
    scores = TEACHER.probabilities(embeddings(span))
    return [scores[name] for name in TYPES[:-1]]


def compare(ours, field, first, second, mask):
    x, y = first[mask], second[mask]
    table = [[int(((x == a) & (y == b)).sum()) for b in TYPES] for a in TYPES]
    return {
        "n": len(x), "same": int((x == y).sum()),
        "mean_absolute_score_difference": float(np.abs(ours[mask] - field[mask]).mean()),
        "batch_to_field": table,
    }


def main():
    run = Run("0630 California label crosscheck", ["load", "field preprocessing", "compare"])
    with run.stage("load"):
        assert "torch" not in sys.modules
        index = [json.loads(s) for s in (BOUTS / "index.jsonl").read_text().splitlines() if s]
        places = Regions.load(PLACES)
        with np.load(PILOT_FEATURES) as f:
            assert f["head_hash"] == digest(HEAD)
            assert f["index_hash"] == digest(BOUTS / "index.jsonl")
            use = np.array([places.assign(index[i]["recording_id"]) == "California" for i in f["ids"]])
            spans = [(index[i]["sample_offset"], index[i]["n_samples"]) for i in f["ids"][use]]
            batch, labels = f["scores"][use], f["labels"][use]
            assert np.array_equal(single(batch), labels)
    with run.stage("field preprocessing") as stage:
        scores = []
        with ProcessPoolExecutor(max_workers=8, initializer=init) as pool:
            for row in pool.map(measure, spans, chunksize=8):
                scores.append(row)
                if len(scores) % 32 == 0 or len(scores) == len(spans):
                    stage.update(len(scores), len(spans))
    with run.stage("compare") as stage:
        field = np.asarray(scores)
        assert np.isfinite(field).all()
        calls = single(field)
        short = np.array([n < 36000 for _, n in spans])
        result = {"head_sha256": digest(HEAD), "order": TYPES}
        for name, mask in [("all", np.ones(len(spans), bool)), ("short", short), ("longer", ~short)]:
            result[name] = compare(batch, field, labels, calls, mask)
        write(HERE / "teacher_check.json", result)
        stage.say(f"{result['all']['same']}/{len(spans)} identical labels")
        print(result["all"])


if __name__ == "__main__":
    main()
