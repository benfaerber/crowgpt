"""The fixed paired order is row, type, then place. Keys never come from scores."""

import json
from itertools import product

import numpy as np

from crowgpt.region import SPECIES
from joint import CHECKPOINT, HERE, PIN, PLACES_ALL, SPLIT, TYPES, WORK, digest

CELLS = tuple(product(TYPES, PLACES_ALL))
BATCH = 64
N = 768
SEEDS = tuple(range(6_300_000, 6_300_000 + N // BATCH))
SETTINGS = {"temperature": 1.1, "top_k": 200, "max_frames": 460, "use_cache": True}
DRAWS = WORK / "generated"
EMBEDDED = WORK / "heard"
TOTAL = len(CELLS) * N


def batches():
    for block, seed in enumerate(SEEDS):
        rows = np.arange(block * BATCH, (block + 1) * BATCH)
        for column, (call, place) in enumerate(CELLS):
            key = f"{block:02d}-{column:02d}.npz"
            yield key, seed, call, place, rows * len(CELLS) + column


def recipe():
    training = json.loads((HERE / "training.json").read_text())
    judges = json.loads((HERE / "judges.json").read_text())
    split = digest(SPLIT)
    assert training["split_sha256"] == judges["split_sha256"] == split
    assert digest(CHECKPOINT) == training["sha256"]
    assert digest(HERE / "labels.json") == training["labels_sha256"]
    return {"split_hash": split, "model_hash": training["sha256"],
            "judge_report_hash": digest(HERE / "judges.json"),
            "settings": SETTINGS, "decoder": "finetuned", "species": SPECIES,
            "pin": PIN, "batch": BATCH, "batch_seeds": list(SEEDS),
            "types": list(TYPES), "regions": list(PLACES_ALL), "per_cell": N}


def ledger():
    saved = json.loads((HERE / "draws.json").read_text())
    assert saved == recipe()
    return saved


def verify(file, manifest, job):
    _, seed, call, place, ids = job
    assert np.array_equal(file["ids"], ids)
    for key in ("split_hash", "model_hash", "pin"):
        assert file[key].item() == manifest[key]
    assert (file["seed"].item(), file["call"].item(), file["region"].item()) == (seed, call, place)
    lengths = file["lengths"]
    assert len(lengths) == BATCH and (lengths >= 0).all() and (lengths % 320 == 0).all()
    tokens = file["tokens"]
    assert len(tokens) == lengths.sum() // 320 * 8
    assert np.array_equal(tokens // 1024, np.arange(len(tokens)) % 8)
