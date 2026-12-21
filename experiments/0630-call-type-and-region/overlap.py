"""Run 0625's collision-checked screen against the identical retained audio."""

import json

import numpy as np

from crowgpt.judge import NGRAM_FRAMES, NgramIndex
from crowgpt.progress import Run
from grid import DRAWS, TOTAL, batches, ledger, verify
from joint import HERE, JOINT_TOKENS, checked_split, token_hashes, write
from memorisation import CACHE, K, KINDS, check_augmented, per_set, retained


def generated(manifest):
    rows = [None] * TOTAL
    for job in batches():
        with np.load(DRAWS / job[0]) as f:
            verify(f, manifest, job)
            sizes = f["lengths"] // 320 * K
            pieces = np.split(f["tokens"], np.cumsum(sizes)[:-1])
            for i, piece in zip(f["ids"], pieces, strict=True):
                assert rows[i] is None
                rows[i] = piece
    assert all(row is not None for row in rows)
    return rows


def flagged(report):
    coarse = report["codebook_0"]
    return (report["all_codebooks"]["generated"]["16"]["hits"] > 0
            or report["supplementary_all_codebooks_16"]["generated_hits"] > 0
            or coarse["generated"]["16"]["rate"] >= 2 * coarse["real"]["16"]["rate"] + .01)


def main():
    run = Run("0630 memorisation", ["load", *KINDS, "augmented"])
    with run.stage("load") as stage:
        manifest = ledger()
        split = checked_split()
        old = json.loads((HERE / "counts.json").read_text())
        new = json.loads((HERE / "labels.json").read_text())
        # check_data.py compared 0625 with 0074. make_tokens.py checked
        # every codec byte again against the derived CawDex token copy.
        assert old["inputs"] == token_hashes() and new["inputs"] == token_hashes(JOINT_TOKENS)
        report = json.loads((CACHE / "reference.json").read_text())
        assert report["split_hash"] == manifest["split_hash"]
        train = retained("train", split["train"])
        assert len(train) == report["canonical_train"]
        copies = [s for s in train[:100] if len(s) >= max(NGRAM_FRAMES) * K][:8]
        assert len(copies) == 8
        samples = generated(manifest)
        report.update(model_hash=manifest["model_hash"], generated=len(samples))
        stage.say(f"{len(samples):,} generated, including unscorable clips")
    for name, stages in KINDS.items():
        with run.stage(name) as stage:
            index = NgramIndex(K, stages=stages)
            index.tables = {n: np.load(CACHE / f"{name}-{n}.npy", mmap_mode="r") for n in NGRAM_FRAMES}
            assert {str(n): len(t) for n, t in index.tables.items()} == report[name]["unique_hashes"]
            assert all(rate == 1 for rate in index.hit_rate(copies).values())
            report[name]["generated"] = per_set(index, train, samples, arms=True, progress=stage.update)
    with run.stage("augmented") as stage:
        other = check_augmented(samples, stage)
        training = json.loads((HERE / "training.json").read_text())
        assert len(train) + other["augmented_train"] == training["train_sequences"]
        report["supplementary_all_codebooks_16"] = other
        report["flag"] = flagged(report)
        write(HERE / "memorisation.json", report)
        print("flag", report["flag"], "coarse 16", report["codebook_0"]["generated"]["16"]["rate"])


if __name__ == "__main__":
    main()
