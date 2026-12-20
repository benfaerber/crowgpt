"""The generator's n-gram check on just the retained train and test groups."""

import argparse
import json
from collections import defaultdict

import numpy as np

from crowgpt.judge import NGRAM_FRAMES, NgramIndex
from crowgpt.progress import Run
from crowgpt.region import SPECIES
from study import (
    ARMS, HERE, N_PINS, ORIGINAL, REPLICATION, SPLIT, TOKENS, WORK, digest, records, split_info, write,
)

K = 8
KINDS = {"codebook_0": 1, "all_codebooks": K}
CACHE = WORK / "overlap"


def retained(name, groups):
    """Disk prefix and EOS stripped. Never index augmented variants."""
    manifest = json.loads((TOKENS / "manifest.json").read_text())
    assert manifest["n_codebooks"] == K
    stream = np.memmap(TOKENS / f"{name}.u16", mode="r", dtype=np.uint16)
    keep = set(groups)
    prefix = manifest["prefix_len"]
    sequences = []
    for r in records(name):
        if r["group_key"] in keep and (name == "train" or r["species"] == SPECIES):
            start = r["start"]
            seq = stream[start + prefix:start + r["length"] - 1]
            assert len(seq) % K == 0 and stream[start + r["length"] - 1] == manifest["eos"]
            sequences.append(np.asarray(seq))
    return sequences


def generated(trial=ORIGINAL):
    ledger = trial.ledger()
    table = {}
    expected = digest(SPLIT)
    for path in sorted((WORK / trial.kind).glob("*.npz")):
        with np.load(path) as raw:
            assert raw["split_hash"].item() == expected and raw["model_hash"].item() == ledger["model_hash"]
            lengths, tokens = raw["lengths"], raw["tokens"]
            assert (lengths % 320 == 0).all() and len(lengths) == ledger["batch"]
            sizes = lengths // 320 * K
            assert len(tokens) == sizes.sum()
            assert np.array_equal(tokens // 1024, np.arange(len(tokens)) % K)
            streams = np.split(tokens, np.cumsum(sizes)[:-1])
            pin, seed, region = raw["pin"].item(), raw["seed"].item(), raw["region"].item()
            for pos, (i, flat, size) in enumerate(zip(raw["ids"], streams, sizes, strict=True)):
                assert i not in table and len(flat) == size
                draw, arm = divmod(int(i), len(ARMS))
                batch, index = divmod(draw, ledger["batch"])
                assert ARMS[arm] == region and ledger["pins"][draw // trial.per_pin] == pin
                assert ledger["batch_seeds"][batch] == seed and pos == index
                table[i] = flat
    assert sorted(table) == list(range(N_PINS * trial.per_pin * len(ARMS)))
    return [table[i] for i in range(len(table))]


def matches(hashes, table):
    if not len(table):
        return np.empty(0, dtype=int)
    indices = np.minimum(np.searchsorted(table, hashes), len(table) - 1)
    return np.flatnonzero(table[indices] == hashes)


def exact_hits(index, training, sequences, n, on_match=None):
    """Verify every all-codebook candidate against the actual token bytes.

    The project's frame hash packs 80 bits into uint64. A true copy is
    always a candidate but a collision is possible, especially at stage 7.
    """
    wanted = defaultdict(lambda: defaultdict(set))
    hits = set()
    for i, seq in enumerate(sequences):
        hashed = index._hash(index._frame_ids(seq), n)
        for j in matches(hashed, index.tables[n]):
            key = seq[j * K:(j + n) * K].astype(np.uint16, copy=False).tobytes()
            wanted[hashed[j]][key].add((i, int(j)))
    if not wanted:
        return hits
    table = np.sort(np.array(list(wanted), dtype=np.uint64))
    for ref, seq in enumerate(training):
        hashed = index._hash(index._frame_ids(seq), n)
        for j in matches(hashed, table):
            key = seq[j * K:(j + n) * K].astype(np.uint16, copy=False).tobytes()
            for i, offset in wanted[hashed[j]].pop(key, ()):
                if on_match:
                    on_match(i, offset, ref, int(j))
                hits.add(i)
    return hits


def per_set(index, training, sequences, arms=False, progress=None):
    """Use the project's rates, plus unrounded sample counts and byte checks."""
    rates = index.hit_rate(sequences)
    if progress:
        progress(1, 1 + len(NGRAM_FRAMES))
    rows = {}
    for n in NGRAM_FRAMES:
        eligible = np.array([len(s) >= n * K for s in sequences])
        if index.stages == K:
            found = exact_hits(index, training, sequences, n)
            hit = np.array([i in found for i in range(len(sequences))])
        else:
            hit = np.array([bool(len(matches(index._hash(index._frame_ids(s), n), index.tables[n])))
                            for s in sequences])
        def tally(mask):
            count = int(eligible[mask].sum())
            return {"eligible": count, "hits": int(hit[mask].sum()),
                    "rate": float(hit[mask].sum() / count) if count else None}
        row = tally(slice(None))
        row["index_candidate_rate"] = rates[f"{n}_frames"]
        if index.stages == 1 and row["eligible"]:
            assert round(row["rate"], 4) == row["index_candidate_rate"]
        if arms:
            row["by_request"] = {arm: tally(slice(i, None, len(ARMS))) for i, arm in enumerate(ARMS)}
        rows[str(n)] = row
        if progress:
            progress(1 + len(rows), 1 + len(NGRAM_FRAMES))
    return rows


def build():
    CACHE.mkdir(exist_ok=True)
    run = Run("0625 memorisation baseline", ["read", *KINDS])
    with run.stage("read") as stage:
        split = split_info()
        train = retained("train", split["train"])
        test = retained("test", split["test"])
        copies = [s for s in train[:100] if len(s) >= K * max(NGRAM_FRAMES)][:32]
        assert len(copies) == 32
        counts = json.loads((HERE / "counts.json").read_text())
        assert len(train) == counts["train"]["after"]
        assert len(test) == counts["test"]["american_crow"]
        report = {"split_hash": digest(SPLIT), "canonical_train": len(train),
                  "held_out_american_crow": len(test), "planted_copies": len(copies)}
        stage.say(f"{len(train):,} canonical train, {len(test):,} real test")
    for name, stages in KINDS.items():
        with run.stage(name) as stage:
            index = NgramIndex(K, stages=stages)
            sizes = index.build(train)
            stage.update(1, 3)
            for n, table in index.tables.items():
                np.save(CACHE / f"{name}-{n}.npy", table)
            hits = index.hit_rate(copies)
            assert set(hits.values()) == {1.0}
            stage.update(2, 3)
            real = per_set(index, train, test)
            report[name] = {"unique_hashes": sizes, "planted_hit_rates": hits, "real": real}
            stage.update(3, 3)
            print(name, real)
    write(CACHE / "reference.json", report)


def check_augmented(samples, stage):
    """Supplement the canonical comparison with the other streams the model saw."""
    from crowgpt.tokens import TokenDataset

    data = TokenDataset(TOKENS, "train")
    keep = set(split_info()["train"])
    prefix = data.manifest["prefix_len"]
    aug = [data.stream[r["start"] + prefix:r["start"] + r["length"] - 1]
           for r in data.records if not r["canonical"] and r["group_key"] in keep]
    stage.update(1, 3)
    index = NgramIndex(K)
    index.tables[16] = np.unique(np.concatenate([index._hash(index._frame_ids(a), 16) for a in aug]))
    stage.update(2, 3)
    copies = [s for s in aug[:100] if len(s) >= 16 * K][:8]
    real = retained("test", split_info()["test"])
    hits = exact_hits(index, aug, samples + real + copies, 16)
    assert len(copies) == 8 and all(i + len(samples) + len(real) in hits for i in range(len(copies)))
    stage.update(3, 3)
    return {"augmented_train": len(aug), "planted_hits": len(copies),
            "real_hits": sum(len(samples) <= i < len(samples) + len(real) for i in hits),
            "generated_hits": sum(i < len(samples) for i in hits)}


def check(trial=ORIGINAL):
    title = "0625 memorisation check" if trial == ORIGINAL else "0625 replication memorisation"
    run = Run(title, ["load", *KINDS, "augmented"])
    with run.stage("load") as stage:
        report = json.loads((CACHE / "reference.json").read_text())
        assert report["split_hash"] == digest(SPLIT)
        train = retained("train", split_info()["train"])
        samples = generated(trial)
        report["generated"] = len(samples)
        fit = json.loads((HERE / "training.json").read_text())
        report["model_hash"] = trial.ledger()["model_hash"]
        assert report["model_hash"] == fit["sha256"]
        stage.say(f"{len(samples):,} draws including unscored clips")
    for name, stages in KINDS.items():
        with run.stage(name) as stage:
            index = NgramIndex(K, stages=stages)
            index.tables = {n: np.load(CACHE / f"{name}-{n}.npy", mmap_mode="r") for n in NGRAM_FRAMES}
            report[name]["generated"] = per_set(index, train, samples, arms=True, progress=stage.update)
    with run.stage("augmented") as stage:
        other = check_augmented(samples, stage)
        assert len(train) + other["augmented_train"] == fit["train_sequences"]
        report["supplementary_all_codebooks_16"] = other
    coarse = report["codebook_0"]
    report["flag"] = (report["all_codebooks"]["generated"]["16"]["hits"] > 0
                      or coarse["generated"]["16"]["rate"] >= 2 * coarse["real"]["16"]["rate"] + .01)
    write(trial.folder / "memorisation.json", report)
    print("flag", report["flag"], "coarse 16-frame hit rate", coarse["generated"]["16"]["rate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--build", action="store_true", help="build training indexes and score real references")
    action.add_argument("--replication", action="store_true")
    args = parser.parse_args()
    build() if args.build else check(REPLICATION if args.replication else ORIGINAL)
