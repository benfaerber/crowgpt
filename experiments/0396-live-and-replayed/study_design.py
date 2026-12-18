"""Use only supplied identifiers and documented treatment assignments."""

import zipfile
from pathlib import Path

import call_tables as c
import numpy as np


def book():
    sheets = c.sheets(c.SOURCE / "design.xlsx")
    design = {}
    mappings = {}
    for row in sheets["Live"][1:]:
        sid = int(row["A"])
        design[sid] = ("live", (row["B"], row["C"]))
        mappings[sid] = design[sid][1]
    labels = {1: "fixed", 2: "random", 3: "yoked", 5: "interactive"}
    for row in sheets["Playbacks"][1:]:
        sid = int(row["B"].removeprefix("Pair"))
        label = labels[sid // 1000]
        if row["D"].startswith("RandomCall"):
            label = "random_choice"
        assert sid not in design
        design[sid] = (label, (row["C"],))
        mappings[sid] = (row["C"], row["D"])
    assert len(design) == 104
    return design, mappings


def files():
    with zipfile.ZipFile(c.EVENTS) as z:
        members = c.members(z)
    paths = {}
    for name in members:
        stem = Path(name).stem
        sid = int(stem.split("_")[-1])
        if sid in paths:
            raise ValueError(f"Duplicate session {sid}")
        paths[sid] = c.CACHE / (stem + ".npz")
    return dict(sorted(paths.items()))


def names(path):
    with np.load(path, allow_pickle=False) as z:
        return tuple(z["names"].tolist())


def compare(supplied, path):
    pair = names(path)
    bird, other = supplied
    return set(pair) == {bird, other}, pair.index(bird) if bird in pair else None


def load():
    c.check()
    catalog, mappings = book()
    paths = files()
    listeners = {}
    saved = {}
    bad = []
    reassigned = {}
    for sid, path in paths.items():
        if sid not in catalog:
            continue
        matched, k = compare(mappings[sid], path)
        if not matched:
            bad.append(sid)
        entry = sid
        if sid >= 1000:
            if k is None:
                # Two transposed session numbers. Require both release IDs and
                # a reciprocal unique match. Resolve before any timing comparison.
                lookup = [i for i, v in mappings.items() if set(v) == set(names(path))]
                if len(lookup) != 1 or catalog[lookup[0]][0] != catalog[sid][0]:
                    raise ValueError(sid)
                entry = lookup[0]
                assert set(names(paths[entry])) == set(mappings[sid])
                reassigned[sid] = entry
                k = names(path).index(mappings[entry][0])
            listeners[sid] = k
        elif not matched:
            raise ValueError(sid)
        saved[sid] = catalog[entry]
    audit = {
        "listed": len(catalog),
        "missing": sorted(set(catalog) - set(paths)),
        "unlisted": sorted(set(paths) - set(catalog)),
        "mismatched_ids": bad,
        "reciprocal_rows": reassigned,
    }
    return saved, listeners, {k: paths[k] for k in saved}, audit
