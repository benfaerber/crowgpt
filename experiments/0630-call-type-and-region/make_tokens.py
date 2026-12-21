"""Rewrite only the control ids of a private copy. No codec pass or resplitting."""

import json
from collections import Counter, defaultdict

import numpy as np

from crowgpt.calltype import LABELS, human_labels, label_bouts
from crowgpt.channel import ChannelBuckets
from crowgpt.progress import Run
from crowgpt.region import SPECIES, UNKNOWN, Regions
from crowgpt.tokens import BoutStore, TokenDataset, Vocabulary
from joint import (BOUTS, CALLS, CHECKPOINT, FEATURES, HEAD, HERE, JOINT_TOKENS,
                   MICS, PILOT_FEATURES, PIN, PLACES, PLACES_ALL, SPLIT, TOKENS, TYPES,
                   checked_split, digest, human_type, token_hashes, write)


def table(counter):
    return {p: {t: counter[p, t] for t in TYPES} for p in PLACES_ALL}


def convert(name, index, order, keep, old, machine, human, vocab, stage):
    ds = TokenDataset(TOKENS, name)
    places, mics = Regions.load(PLACES), ChannelBuckets.load(MICS)
    delta = vocab.duration_base - ds.manifest["duration_base"]
    data = ds.stream.copy()
    j = -1
    counts, pins, people, changes = Counter(), Counter(), Counter(), Counter()
    cross = Counter()
    groups = defaultdict(set)
    path = JOINT_TOKENS / f"{name}.jsonl"
    with path.with_suffix(".tmp").open("w") as out:
        for k, row in enumerate(ds.records):
            if row["canonical"]:
                j += 1
            assert j >= 0
            i = order[j]
            src = index[i]
            assert all(row[key] == src[key] for key in ("species", "recording_id", "group_key")), k
            assert row["dur_sec"] == round((src["n_samples"] - row["offset"]) / 24000, 3)
            assert row["call_type"] == old.get(str(i), UNKNOWN)
            call = machine.get(i, UNKNOWN)
            retained = row["group_key"] in keep
            override = name == "train" and retained and i in human
            if override:
                call = human_type(human[i])
            if src["species"] != SPECIES:
                assert call == UNKNOWN
            elif retained and row["canonical"]:
                cell = (places.assign(row["recording_id"]), call)
                counts[cell] += 1
                groups[cell].add(row["group_key"])
                cross[row["call_type"], call] += 1
                if mics.assign(row["recording_id"]) == PIN:
                    pins[cell] += 1
                if override:
                    people[call] += 1
                    if call != machine[i]:
                        changes[call] += 1
            start = row["start"]
            data[start + 1] = vocab.calltype_token(call)
            data[start + 2:start + 4] += delta
            row["call_type"] = call
            out.write(json.dumps(row) + "\n")
            if k % 4096 == 0:
                stage.update(k, len(ds))
    assert j + 1 == len(order)
    path.with_suffix(".tmp").replace(path)
    raw = JOINT_TOKENS / f"{name}.u16"
    data.tofile(raw.with_suffix(".tmp"))
    raw.with_suffix(".tmp").replace(raw)
    check = np.memmap(raw, np.uint16, mode="r")
    for row in ds.records:
        start = row["start"]
        end = start + row["length"]
        assert check[start] == ds.stream[start]
        assert check[start + 1] == vocab.calltype_token(row["call_type"])
        assert np.array_equal(check[start + 2:start + 4], ds.stream[start + 2:start + 4] + delta)
        assert np.array_equal(check[start + 4:end], ds.stream[start + 4:end])
    stage.update(len(ds), len(ds))
    return {"streams_checked": len(ds), "crow_bouts": sum(counts.values()),
            "counts": table(counts), "groups": table(Counter({k: len(g) for k, g in groups.items()})),
            "at_pinned_mic": table(pins), "human": dict(people),
            "human_changed": dict(changes), "old_to_new": {
                a: {b: cross[a, b] for b in TYPES} for a in CALLS}}


def main():
    if CHECKPOINT.exists():
        raise FileExistsError("retain the exact training inputs for the saved checkpoint")
    run = Run("0630 CawDex token copy", ["inputs", "train", "val", "test", "manifest"])
    with run.stage("inputs"):
        split = checked_split()
        counts = json.loads((HERE / "counts.json").read_text())
        assert token_hashes() == counts["inputs"]
        store = BoutStore(BOUTS)
        order = store.split(seed=0)
        old = json.loads((BOUTS / "call_types.json").read_text())["call_types"]
        human = label_bouts(store.index, human_labels())
        with np.load(FEATURES) as f:
            assert f["head_hash"] == digest(HEAD)
            assert f["index_hash"] == digest(BOUTS / "index.jsonl")
            assert np.array_equal(f["ids"], [i for i, r in enumerate(store.index)
                                             if r["species"] == SPECIES])
            machine = dict(zip(f["ids"].tolist(), f["labels"].tolist(), strict=True))
            with np.load(PILOT_FEATURES) as pilot:
                assert pilot["index_hash"] == f["index_hash"] and pilot["head_hash"] == f["head_hash"]
                assert np.array_equal(pilot["ids"], f["ids"])
                transitions = Counter(zip(pilot["labels"].tolist(), machine.values(), strict=True))
        places = Regions.load(PLACES)
        all_rows = Counter((places.assign(store.index[i]["recording_id"]), t)
                           for i, t in machine.items())
        report = {"split_sha256": digest(SPLIT), "head_sha256": digest(HEAD),
                  "labels_sha256": digest(LABELS), "features_sha256": digest(FEATURES),
                  "all_crows": len(machine), "cawdex": table(all_rows),
                  "pilot_to_field": {a: {b: transitions[a, b] for b in TYPES} for a in TYPES}}
        manifest = json.loads((TOKENS / "manifest.json").read_text())
        vocab = Vocabulary(manifest["n_codebooks"], manifest["species"], call_types=TYPES,
                           n_unit_buckets=manifest["n_unit_buckets"])
        assert vocab.prefix_len == manifest["prefix_len"] == 4
        assert vocab.calltype_base == manifest["calltype_base"]
        JOINT_TOKENS.mkdir(exist_ok=True)
        print("All CawDex", Counter(machine.values()), "California", report["cawdex"]["California"])
    for name in ("train", "val", "test"):
        with run.stage(name) as stage:
            report[name] = convert(name, store.index, order[name], set(split[name]), old,
                                   machine, human, vocab, stage)
            assert report[name]["crow_bouts"] == counts[name]["crow_bouts"]
            print(name, report[name]["counts"]["California"], report[name]["human"])
    with run.stage("manifest"):
        manifest.update(call_types=list(TYPES), duration_base=vocab.duration_base,
                        vocab_size=vocab.size)
        write(JOINT_TOKENS / "manifest.json", manifest)
        report["inputs"] = token_hashes(JOINT_TOKENS)
        write(HERE / "labels.json", report)


if __name__ == "__main__":
    main()
