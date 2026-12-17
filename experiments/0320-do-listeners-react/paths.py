"""Where everything lives, and the small helpers every stage shares."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / HERE.name
VIDEO_INDEX = REPO / "experiments" / "0129-dense-video-index"
VIDEO_MANIFEST = DATA_DIR / "experiments" / "0129-dense-video-index" / "manifest.json"
WORKERS = 3

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(VIDEO_INDEX))


def manifest() -> dict[str, dict]:
    return {row["key"]: row for row in json.loads(VIDEO_MANIFEST.read_text())}


def in_development(group: str) -> bool:
    """A quarter of people by hash, plus everyone whose after-call frames were
    seen before the plan was written."""
    if group in seen_before_plan():
        return True
    return int(hashlib.sha256(f"0320:{group}".encode()).hexdigest(), 16) % 4 == 0


@cache
def seen_before_plan() -> frozenset[str]:
    return frozenset(load("seen_before_plan.json")["uploaders"])


def load(name: str):
    return json.loads((OUT_DIR / name).read_text())


def save(name: str, value, folder: Path = OUT_DIR):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(value, indent=1) + "\n")
