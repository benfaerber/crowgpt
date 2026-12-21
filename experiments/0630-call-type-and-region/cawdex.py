"""Fast pilot labeler. The definitive run uses field_labels.py and the same head."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import joblib
import numpy as np
import soxr
from scipy.signal import butter, sosfilt
from threadpoolctl import threadpool_limits

from crowgpt.progress import Run
from crowgpt.region import SPECIES, UNKNOWN
from joint import BOUTS, HEAD, PILOT_FEATURES, ROOT, TYPES, WORK, digest
from hear import Listener

sys.path.insert(0, str(ROOT / "pipelines" / "training"))  # the fitted heads module

RATE = 24000
BATCH = 96
WINDOW = 3 * RATE * 2
HP = np.tile(butter(2, 300, btype="highpass", fs=RATE, output="sos"), (2, 1))
SHARD = ENGINE = None


def head():
    bundle = joblib.load(HEAD)
    assert tuple(bundle["classes"]) == TYPES[:-1] and bundle["multi_label"]
    assert bundle["feature"] == "birdnet_window_mean" and bundle["dim"] == 1024
    return bundle["model"]


def single(scores):
    """Keep only unambiguous positives. Never force a label by normalising OvR scores."""
    positive = scores >= 0.5
    clean = (positive.sum(1) == 1) & (scores.max(1) >= 0.60)
    return np.where(clean, np.asarray(TYPES[:-1])[scores.argmax(1)], UNKNOWN)


def features(sound, engine):
    """Two 300 Hz biquads as in the field analyzer, then BirdNET window means.

    Input is already a crow bout, so do not reselect it by detector score.
    Pad even a short first window. Later windows need 1.5 s as in birdnetlib.
    """
    if not len(sound):
        return np.full(1024, np.nan, dtype=np.float32), np.nan
    y = soxr.resample(sosfilt(HP, sound).astype("f4"), RATE, 2 * RATE)
    outputs = []
    for start in range(0, len(y), WINDOW):
        piece = y[start:start + WINDOW]
        if start and len(piece) < WINDOW // 2:
            break
        frame = np.zeros(WINDOW, dtype="f4")
        frame[:len(piece)] = piece
        outputs.append(engine._forward(frame))
    return np.mean([v for v, _ in outputs], axis=0), max(p for _, p in outputs)


def init():
    global SHARD, ENGINE
    threadpool_limits(limits=1)
    SHARD = np.memmap(BOUTS / f"{SPECIES}.i16", dtype=np.int16, mode="r")
    ENGINE = Listener().embedder


def embed(rows):
    return [features(SHARD[start:start + n].astype("f4") / 32768, ENGINE)
            for start, n in rows]


def main():
    run = Run("0630 CawDex on real crow bouts", ["input", "BirdNET", "CawDex"])
    with run.stage("input") as stage:
        assert "torch" not in sys.modules
        WORK.mkdir(exist_ok=True, parents=True)
        index = BOUTS / "index.jsonl"
        data = [json.loads(s) for s in index.read_text().splitlines() if s]
        rows = [(i, r["sample_offset"], r["n_samples"]) for i, r in enumerate(data)
                if r["species"] == SPECIES]
        ids = np.array([i for i, _, _ in rows])
        tasks = [(offset, length) for _, offset, length in rows]
        model = head()
        stage.say(f"{len(rows)} American Crow bouts")
        print(f"CawDex loaded, {len(rows)} bouts", flush=True)
    with run.stage("BirdNET") as stage:
        values = []
        stage.update(0, len(rows))
        batches = [tasks[p:p + BATCH] for p in range(0, len(rows), BATCH)]
        with ProcessPoolExecutor(max_workers=8, initializer=init) as pool:
            for part in pool.map(embed, batches):
                values.extend(part)
                stage.update(len(values), len(rows))
                if len(values) % (BATCH * 32) == 0:
                    print(stage.run.state["BirdNET"]["note"], flush=True)
    with run.stage("CawDex") as stage:
        x = np.stack([v for v, _ in values])
        scores = model.predict_proba(x)
        assert scores.shape == (len(ids), len(TYPES) - 1) and np.isfinite(scores).all()
        names = single(scores)
        with PILOT_FEATURES.with_suffix(".tmp").open("wb") as handle:
            np.savez(handle, ids=ids, x=x, crow=[p for _, p in values], scores=scores,
                     labels=names, index_hash=digest(index), head_hash=digest(HEAD))
        PILOT_FEATURES.with_suffix(".tmp").replace(PILOT_FEATURES)
        stage.say(str(dict(zip(*np.unique(names, return_counts=True)))))


if __name__ == "__main__":
    main()
