"""Keep 0625's split and microphone map. Relabel a copy of 0074's streams."""

import json
import sys
from pathlib import Path

from crowgpt.region import REGIONS, UNKNOWN

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = HERE.parent / "0625-region-token"
sys.path.insert(0, str(BASE))
from study import MICS, PLACES, SPLIT, digest, split_info, write  # noqa: E402

WORK = ROOT / "data" / "experiments" / HERE.name
TOKENS = ROOT / "data" / "crowgpt" / "tokens-6s-ct"
BOUTS = TOKENS.parent / "bouts-6s"
HEAD = ROOT / "pipelines" / "training" / "models" / "american-crow" / "calltype_clf.joblib"
PILOT_FEATURES = WORK / "cawdex.npz"
JOINT_TOKENS = WORK / "tokens-6s-cawdex-field"
FEATURES = WORK / "cawdex-field.npz"
TYPE_JUDGE = WORK / "type-field.joblib"
CHECKPOINT = ROOT / "crowgpt" / "results" / "model-calltype-region-0630-field" / "model.pt"
CALLS = ("alarm call", "begging", "call", "song", UNKNOWN)
TYPES = ("alarm call", "begging", "rattle", "song", "flight call", UNKNOWN)
PLACES_ALL = (*REGIONS, UNKNOWN)
PIN = "channel-015"


def checked_split():
    reference = json.loads((BASE / "training.json").read_text())
    assert digest(SPLIT) == reference["split_sha256"]
    split = split_info()
    for name, expected in split["inputs"].items():
        path = SPLIT.parent / name if name in (MICS.name, PLACES.name) else TOKENS.parent / "tokens-6s" / name
        assert digest(path) == expected, name
    assert PIN in split["pins"]
    return split


def token_hashes(folder=TOKENS):
    return {p.name: digest(p) for p in sorted(folder.iterdir())
            if p.suffix in (".json", ".jsonl", ".u16")}


def human_type(label):
    """0121 renamed the old 'call' class. Never shift ids in an old checkpoint."""
    return "rattle" if label == "call" else label
