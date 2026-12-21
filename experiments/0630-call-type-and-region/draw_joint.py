"""Sample all 42 requests with matched seeds, saving even empty draws."""

import json
import time

import numpy as np
import torch

from crowgpt.progress import Run
from crowgpt.region import SPECIES
from crowgpt.sample import Sampler
from crowgpt.train import require_device
from grid import BATCH, CELLS, DRAWS, SETTINGS, TOTAL, batches, recipe, verify
from joint import CHECKPOINT, HERE, PIN, PLACES_ALL, TYPES, write
from draw import render


@torch.inference_mode()
def main():
    run = Run("0630 matched type and region draws", ["load", "generate"])
    with run.stage("load") as stage:
        manifest = recipe()
        path = HERE / "draws.json"
        if path.exists() and json.loads(path.read_text()) != manifest:
            raise ValueError("the draw recipe changed")
        DRAWS.mkdir(parents=True, exist_ok=True)
        model = Sampler(CHECKPOINT, device=require_device(), decoder_state="finetuned")
        assert model.device == "cuda" and model.vocabulary.regions == list(PLACES_ALL)
        assert model.vocabulary.call_types == list(TYPES)
        assert len({tuple(model._prefix(SPECIES, t, PIN, r).written)
                    for t, r in CELLS}) == len(CELLS)
        write(path, manifest)
        stage.say(f"{TOTAL:,} matched draws at {PIN}")
        print("Loaded", manifest["model_hash"], flush=True)
    with run.stage("generate") as stage:
        stage.update(0, TOTAL)
        for n, job in enumerate(batches(), 1):
            key, seed, call, place, ids = job
            path = DRAWS / key
            start = time.monotonic()
            if not path.exists():
                streams = model.batch_tokens([SPECIES] * BATCH, call_type=call, region=place,
                                             channel=PIN, seed=seed, **SETTINGS)
                sounds = render(model, streams)
                with path.with_suffix(".tmp").open("wb") as out:
                    np.savez(out, ids=ids, seed=seed, call=call, region=place, pin=PIN,
                             split_hash=manifest["split_hash"], model_hash=manifest["model_hash"],
                             tokens=np.concatenate(streams).astype(np.uint16),
                             lengths=list(map(len, sounds)), audio=np.concatenate(sounds))
                path.with_suffix(".tmp").replace(path)
            with np.load(path) as data:
                verify(data, manifest, job)
                assert len(data["audio"]) == data["lengths"].sum()
            stage.update(n * BATCH, TOTAL, extra=f"{call} · {place}")
            print(key, round(time.monotonic() - start, 2), stage.run.state["generate"]["note"],
                  flush=True)


if __name__ == "__main__":
    main()
