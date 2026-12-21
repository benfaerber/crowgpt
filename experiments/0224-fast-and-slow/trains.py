"""Load the same pulse times across the three independent rattle searches."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0223-distinct-trains"))
from distinct import distinct

# isort: split
from functools import lru_cache

from archive import audio, catalog
from matches import F
from paired import primary
from transfer import OUT as ANNOTATED
from transfer import files, readwindow, select, sf


def hooded(h, minimum=10):
    return [
        {
            "id": r["id"],
            "group": r["date"],
            "source": "hooded",
            "half": h,
            "train": r["train"],
            "lc": r["lc"],
            "mave": r["mave"],
            "coo": r["coo"],
            "click": r["click"],
        }
        for r in primary(h)
        if r["train"] and r["train"]["n"] >= minimum
    ]


def labeled(minimum=10):
    g, _ = select(json.loads((ANNOTATED / "events.json").read_text()))
    return [
        {
            "id": r["id"],
            "group": r["who"],
            "source": "american",
            "half": r["half"],
            "time": s["time"],
            "train": s["train"],
        }
        for r, s in g
        if s and s["train"]["n"] >= minimum
    ]


def novel():
    return [
        {
            "id": r["id"],
            "group": r["who"],
            "source": "archive",
            "half": r["half"],
            "train": r["train"],
            "species": r["species"],
            "grade": r["grade"],
            "score": r["score"],
            "unseen": not r["seen_person"],
        }
        for r in distinct()
    ]


@lru_cache(maxsize=3)
def sources(which):
    if which == "american":
        return files()
    src = F.corpus() if which == "hooded" else catalog()
    return {r["id"]: r for r in src}


def sound(r):
    src = sources(r["source"])[r["id"]]
    if r["source"] == "hooded":
        return F.load(src)
    if r["source"] == "archive":
        return audio(src)
    with sf.SoundFile(src["path"]) as f:
        y, _ = readwindow(f, r["time"])
    return y


def as_sequence(r):
    return {"who": r["group"], "rid": r["id"], "species": "rattle"}, {
        "d": np.diff(r["train"]["pulses"]) * 2.0
    }
