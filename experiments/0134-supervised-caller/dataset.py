"""Load the two reviewed decks, preserving the original randomized A/B order."""
from pathlib import Path
from collections import Counter
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "0133-bill-and-throat"
sys.path.insert(0, str(PREV))
from inventory import OUT as DATA, OLD, read, dump, Run
from crossposts import groups

OUT = DATA.parent / HERE.name
LABELS = {"A", "B", "Neither", "Both", "Unclear"}


def inventory():
    source = read(DATA / "inventory.json")
    heads = np.loadtxt(PREV / "heads.txt").reshape(-1, 2, 2) * 2.24
    rows = []
    for directory, deck, prefix, events in [
        (OLD, "0132", "C", source["dev"]), (DATA, "0133", "P", source["pairs"])
    ]:
        key = read(directory / "key.json")
        review = read(directory / "reviews" / (deck + "-first.json"))
        ids = key["ids"][:key.get("primary", len(key["ids"]))]
        if (ids != [e["id"] for e in events] or review["version"] != key["version"]
                or review["slot"] != "first" or (deck == "0132" and len(heads) != len(ids))):
            raise ValueError("Review or head points do not match deck")
        for i, event in enumerate(events):
            tag = f"{prefix}{i+1:03}"
            label = review["answers"][tag]
            if label not in LABELS or len(event["birds"]) != 2:
                raise ValueError(tag)
            rows.append(dict(**event, tag=tag, deck=deck, label=label,
                             heads=heads[i].tolist() if deck == "0132" else None))
    if any(len(set(e[k] for e in rows)) != len(rows) for k in ("id", "key", "up")):
        raise ValueError("Repeated clip or uploader needs grouping before evaluation")
    components = groups(rows)
    data = [rows[g[0]] for g in components]
    rng = np.random.default_rng(134)
    for deck in ("0132", "0133"):
        indices = [i for i,e in enumerate(data) if e["deck"] == deck]
        for j,i in enumerate(rng.permutation(indices)):
            data[i]["fold"] = j % 5
    if len(rows) != 119 or len(data) != 116:
        raise ValueError("Unexpected dataset version")
    summary = dict(raw=dict(Counter(e["label"] for e in rows)),
                   retained=dict(Counter(e["label"] for e in data)),
                   cluster_sizes=[len(g) for g in components if len(g)>1])
    return data, summary


def load(e):
    with np.load(DATA/"clips"/(e["id"]+".npz")) as raw:
        # Same moving crops as the development midpoint head labels.
        pixels, db = raw["pixels"], raw["db"]
    if pixels.shape != (2,41,224,224) or db.shape != (41,) or not np.isfinite(db).all():
        raise ValueError("Bad crop or audio array")
    return pixels, db


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data, counts = inventory()
    dump(OUT/"cards.json",data)
    dump(OUT/"counts.json",counts)
    print(counts)
