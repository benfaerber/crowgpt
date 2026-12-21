"""Check that the joint model sees the same recordings and bytes as 0625."""

from collections import Counter, defaultdict

import numpy as np

from crowgpt.channel import ChannelBuckets
from crowgpt.progress import Run
from crowgpt.region import SPECIES, Regions
from crowgpt.tokens import TokenDataset
from joint import (CALLS, HERE, MICS, PIN, PLACES, PLACES_ALL, SPLIT,
                   TOKENS, checked_split, digest, token_hashes, write)


def check(name, split, stage):
    ref = TokenDataset(TOKENS.parent / "tokens-6s", name)
    ct = TokenDataset(TOKENS, name)
    assert ct.manifest["call_types"] == list(CALLS) and ct.manifest["prefix_len"] == 4
    assert ref.manifest["species"] == ct.manifest["species"]
    assert len(ref) == len(ct)
    places, mics = Regions.load(PLACES), ChannelBuckets.load(MICS)
    keep = set(split[name])
    rows = Counter()
    by_pin = Counter()
    groups = defaultdict(set)
    total = len(ct)
    for i, (a, b) in enumerate(zip(ref.records, ct.records, strict=True)):
        assert all(a[k] == b[k] for k in a if k not in ("start", "length", "call_type")), i
        x, y = ref.sequence(i), ct.sequence(i)
        assert len(y) == len(x) + 1 and (x[0] == y[0])
        assert np.array_equal(x[3:], y[4:]), ("codec", i)
        assert y[1] == ct.manifest["calltype_base"] + CALLS.index(b["call_type"])
        assert (y[2:4] == x[1:3] + len(CALLS)).all()
        if b["species"] == SPECIES and b["canonical"] and b["group_key"] in keep:
            region = places.assign(b["recording_id"])
            cell = (region, b["call_type"])
            rows[cell] += 1
            groups[cell].add(b["group_key"])
            if mics.assign(b["recording_id"]) == PIN:
                by_pin[cell] += 1
        if i % 4096 == 0 or i + 1 == total:
            stage.update(i + 1, total)

    def table(count):
        return {place: {call: count[(place, call)] for call in CALLS} for place in PLACES_ALL}

    return {"streams_checked": total, "crow_bouts": sum(rows.values()),
            "counts": table(rows), "at_pinned_mic": table(by_pin),
            "groups": table(Counter({key: len(g) for key, g in groups.items()}))}


def main():
    run = Run("0630 joint token inputs", ["split", "train", "val", "test"])
    with run.stage("split"):
        split = checked_split()
        report = {"split_sha256": digest(SPLIT), "inputs": token_hashes()}
    for part in ("train", "val", "test"):
        with run.stage(part) as stage:
            report[part] = check(part, split, stage)
            print(part, report[part]["crow_bouts"], report[part]["counts"]["California"])
    write(HERE / "counts.json", report)


if __name__ == "__main__":
    main()
