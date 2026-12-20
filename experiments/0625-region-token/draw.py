"""Matched draws. Every requested row survives to the denominator, including silence."""

import argparse
import json

import numpy as np
import torch

from crowgpt.codec import HOP
from crowgpt.progress import Run
from crowgpt.region import SPECIES
from crowgpt.sample import Sampler
from crowgpt.train import require_device
from study import (
    ARMS, CHECKPOINT, HERE, N_PINS, ORIGINAL, REPLICATION, SPLIT, WORK, digest, split_info, write,
)

BATCH = 64
SETTINGS = dict(temperature=1.1, top_k=200, max_frames=460, use_cache=True)
OUT = WORK / ORIGINAL.kind


def batches(pins, trial=ORIGINAL):
    """Id order after sorting is microphone, paired draw, then request."""
    assert trial.per_pin % BATCH == 0 and len(pins) == N_PINS
    for pin_index, pin in enumerate(pins):
        for start in range(0, trial.per_pin, BATCH):
            base = pin_index * trial.per_pin + start
            seed = trial.first_seed + base // BATCH
            for column, region in enumerate(ARMS):
                ids = np.arange(base, base + BATCH) * len(ARMS) + column
                yield f"{base // BATCH:04d}-{column}", pin, seed, region, ids


def render(sampler, streams, keep=None):
    sounds = []
    for flat in streams:
        if not len(flat):
            sounds.append(np.empty(0, dtype="f4"))
            continue
        codes = sampler.codec.unflatten(flat)
        assert codes.size == flat.size and codes.min() >= 0 and codes.max() < 1024
        sound = sampler.codec.decode(torch.from_numpy(codes[:keep]))[0]
        assert len(sound) == codes.shape[1] * HOP and np.isfinite(sound).all()
        sounds.append(sound)
    return sounds


@torch.inference_mode()
def main(trial=ORIGINAL):
    title = "0625 matched region draws" if trial == ORIGINAL else "0625 replication draws"
    run = Run(title, ["load", "generate"])
    with run.stage("load") as stage:
        train = json.loads((HERE / "training.json").read_text())
        judged = json.loads((HERE / "judge.json").read_text())
        split_hash, model_hash = digest(SPLIT), digest(CHECKPOINT)
        assert train["split_sha256"] == judged["split_sha256"] == split_hash
        assert model_hash == train["sha256"]
        pins = split_info()["pins"]
        sampler = Sampler(CHECKPOINT, device=require_device(), decoder_state="finetuned")
        assert sampler.device == "cuda" and sampler.vocabulary.regions == list(ARMS)
        assert not sampler.vocabulary.call_types
        out = WORK / trial.kind
        out.mkdir(parents=True, exist_ok=True)
        jobs = list(batches(pins, trial))
        manifest = {
            "split_hash": split_hash, "model_hash": model_hash, "settings": SETTINGS,
            "decoder": "finetuned", "species": SPECIES, "batch": BATCH, "arms": list(ARMS),
            "per_pin": trial.per_pin, "pins": pins, "batch_seeds": sorted({s for _, _, s, _, _ in jobs}),
        }
        if trial == REPLICATION:
            prior = ORIGINAL.ledger()
            assert not set(prior["batch_seeds"]) & set(manifest["batch_seeds"])
            assert all(prior[k] == v for k, v in manifest.items() if k not in ("batch_seeds", "per_pin"))
        ledger = trial.folder / "draws.json"
        if ledger.is_file() and json.loads(ledger.read_text()) != manifest:
            raise ValueError("the draw recipe changed")
        write(ledger, manifest)
        assert trial.ledger() == manifest
        stage.say(f"Step {train['selected_step']}, {len(pins)} pins, {len(ARMS)} requests each")
    with run.stage("generate") as stage:
        total = len(jobs) * BATCH
        stage.update(0, total)
        for i, (key, pin, seed, region, ids) in enumerate(jobs, 1):
            path = out / f"{key}.npz"
            if path.exists():
                with np.load(path) as saved:
                    assert np.array_equal(ids, saved["ids"])
                    assert saved["split_hash"].item() == split_hash and saved["model_hash"].item() == model_hash
                    assert (saved["pin"].item(), saved["seed"].item(), saved["region"].item()) == (pin, seed, region)
            else:
                streams = sampler.batch_tokens([SPECIES] * BATCH, channel=pin, region=region,
                                               seed=seed, **SETTINGS)
                audio = render(sampler, streams)
                assert len(audio) == len(ids)
                with path.with_suffix(".tmp").open("wb") as f:
                    np.savez(f, ids=ids, model_hash=model_hash, split_hash=split_hash, seed=seed,
                             region=region, pin=pin, audio=np.concatenate(audio), lengths=list(map(len, audio)),
                             tokens=np.concatenate(streams).astype(np.uint16))
                path.with_suffix(".tmp").replace(path)
            stage.update(i * BATCH, total, extra=f"{pin} · {region}")
            if i == 1 or i % len(ARMS) == 0:
                print(stage.run.state["generate"]["note"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replication", action="store_true")
    main(REPLICATION if parser.parse_args().replication else ORIGINAL)
