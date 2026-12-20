"""Paths and fixed choices shared by the separate GPU and BirdNET programs."""

import hashlib
import json
from pathlib import Path

from crowgpt.region import REGIONS, UNKNOWN

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "data" / "experiments" / HERE.name
BOUTS = ROOT / "data" / "crowgpt" / "bouts-6s"
TOKENS = ROOT / "data" / "crowgpt" / "tokens-6s"
CHECKPOINT = ROOT / "crowgpt" / "results" / "model-region-0625" / "model.pt"
DATABASE = ROOT / "data" / "corvid.db"
PLACES = WORK / "regions.json"
MICS = WORK / "channels.json"
SPLIT = WORK / "split.json"
DESCRIPTORS = WORK / "quiet.npz"
ARMS = (*REGIONS, UNKNOWN)
WEST = ("California", "Interior West")
EAST = ("Midwest", "South", "Northeast")
SEED = 625
N_PER_PIN = 512
N_PINS = 4
N_CLUSTERS = 32


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write(path, payload):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, allow_nan=False, indent=2) + "\n")
    tmp.replace(path)


def records(split):
    with (TOKENS / f"{split}.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["canonical"]:
                yield row


def split_info():
    return json.loads(SPLIT.read_text())
