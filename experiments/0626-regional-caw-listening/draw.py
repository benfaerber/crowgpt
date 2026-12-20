"""Fresh single-bout CPU draws using the website's one-second rule."""

import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from crowgpt import releases
from crowgpt.progress import Run
from crowgpt.region import REGIONS, SPECIES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "data/experiments" / HERE.name
TRAIN = HERE.parent / "0625-region-token/training.json"
BASE = {"crowgpt2": 62_600_000, "candidate": 62_610_000}
CHANNEL = "channel-015"
RATE = 24_000
PRIMARY = 3 * len(REGIONS)
SLOTS = PRIMARY + 2
RETRIES = 4


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def wav(path, sound):
    sound = np.asarray(sound, dtype=np.float32)
    if sound.ndim != 1 or not np.isfinite(sound).all() or not np.any(sound):
        raise ValueError("Invalid audio")
    # Same peak, file format and sample rate for every clip, including references.
    sf.write(path, sound / np.max(np.abs(sound)) * 0.95, RATE, subtype="PCM_16")


def draw(sampler, arm, slot, sampling, progress):
    options = {}
    if arm == "candidate":
        options.update(channel=CHANNEL, region=REGIONS[slot % len(REGIONS)])
    attempts = []
    for i in range(100):
        seed = BASE[arm] + 100 * slot + i
        sound = np.asarray(sampler.audio(SPECIES, seed=seed, **sampling, **options))
        if sound.ndim != 1 or not np.isfinite(sound).all():
            raise ValueError("Invalid model output")
        attempts.append({"seed": seed, "samples": len(sound)})
        if len(sound) >= RATE:
            return sound, {"slot": slot, **options, "attempts": attempts,
                           "failed_requests": i // RETRIES, "seed": seed, "samples": len(sound)}
        progress()
    raise RuntimeError("Seed range exhausted")


def main():
    import torch
    from crowgpt.sample import Sampler

    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    run = Run("0626 blind listening draws", ["recipes", "sample"])
    with run.stage("recipes") as stage:
        WORK.mkdir(parents=True, exist_ok=True)
        release = releases.load("crowgpt2")
        training = json.loads(TRAIN.read_text())
        paths = {"crowgpt2": release.checkpoint, "candidate": ROOT / training["checkpoint"]}
        recipe = {"hashes": {arm: digest(p) for arm, p in paths.items()},
                  "decoder": release.decoder_state, "sampling": release.sampling,
                  "species": release.species, "channel": CHANNEL, "regions": list(REGIONS),
                  "base": BASE, "device": "cpu", "torch": str(torch.__version__)}
        if (recipe["hashes"]["candidate"] != training["sha256"]
                or release.decoder_state != "finetuned" or release.species != SPECIES
                or release.sampling != dict(temperature=1.1, top_k=200, max_frames=460)):
            raise ValueError("Checkpoint or recipe differs from the plan")
        ledger = WORK / "draws.json"
        state = {"recipe": recipe, "rows": {arm: [] for arm in BASE}}
        if ledger.exists():
            state = json.loads(ledger.read_text())
            if state["recipe"] != recipe:
                raise ValueError("Cached draws use another recipe")
        stage.update(1, 1)

    with run.stage("sample") as stage:
        total = len(BASE) * SLOTS
        def update():
            stage.update(sum(map(len, state["rows"].values())), total, "fresh listening clips")

        update()
        for arm, checkpoint in paths.items():
            rows = state["rows"][arm]
            for i, row in enumerate(rows):
                if row["slot"] != i or digest(WORK / row["file"]) != row["sha256"]:
                    raise ValueError("Cached draws have changed")
            if len(rows) == SLOTS:
                continue
            sampler = Sampler(checkpoint, decoder_state=release.decoder_state, device="cpu")
            for slot in range(len(rows), SLOTS):
                audio, row = draw(sampler, arm, slot, release.sampling, update)
                path = WORK / f"{arm}-{slot:02}.wav"
                wav(path, audio)
                rows.append(row | {"file": path.name, "sha256": digest(path)})
                save(ledger, state)
                update()
            del sampler
        print("Retained", total, "fresh clips.")


if __name__ == "__main__":
    main()
