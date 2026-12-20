"""Render the same draws with only codebooks 0–4, then compare the locked judge."""

import argparse
import json

import numpy as np

from crowgpt.progress import Run
from region_contrasts import Experiment
from run import TABLE, grid, predict, save_decisions, votes
from study import ARMS, CHECKPOINT, HERE, N_PER_PIN, N_PINS, WORK, digest, write

DECISIONS = HERE / "decisions-five.csv.gz"


def decode(ledger):
    import torch
    from crowgpt.codec import HOP
    from crowgpt.sample import Sampler
    from crowgpt.train import require_device
    from draw import OUT, render

    dest = WORK / "five"
    dest.mkdir(exist_ok=True)
    with Run("0625 render five codebooks", ["decode"]).stage("decode") as stage:
        assert digest(CHECKPOINT) == ledger["model_hash"]
        sampler = Sampler(CHECKPOINT, device=require_device(), decoder_state="finetuned")
        k = sampler.vocabulary.n_codebooks
        files = sorted(OUT.glob("*.npz"))
        assert k == 8 and len(files) * ledger["batch"] == N_PINS * N_PER_PIN * len(ARMS)
        stage.update(0, len(files))
        for i, path in enumerate(files, 1):
            target = dest / path.name
            original = digest(path)
            if target.is_file():
                with np.load(target) as old:
                    assert old["original"].item() == original
            else:
                with np.load(path) as source:
                    assert source["model_hash"].item() == ledger["model_hash"]
                    assert source["split_hash"].item() == ledger["split_hash"]
                    ids, samples = source["ids"], source["lengths"]
                    sizes = samples // HOP * k
                    streams = np.split(source["tokens"], np.cumsum(sizes)[:-1])
                with torch.inference_mode():
                    waves = render(sampler, streams, keep=5)
                assert np.array_equal(samples, list(map(len, waves)))
                with target.with_suffix(".tmp").open("wb") as f:
                    np.savez(f, ids=ids, lengths=samples, audio=np.concatenate(waves),
                             split_hash=ledger["split_hash"], original=original)
                target.with_suffix(".tmp").replace(target)
            stage.update(i, len(files))


def compare(full, five, experiment):
    assert np.array_equal(full["samples"], five["samples"])
    eight, fewer = votes(full["west"]), votes(five["west"])
    paired = np.isfinite(eight) & np.isfinite(fewer)
    delta = experiment.compare(eight, fewer)
    return {
        "scored": int(np.isfinite(fewer).sum()), "both_scored": int(paired.sum()),
        "five": experiment.binary(fewer),
        "five_confident": experiment.binary(np.where(five["crow"] >= .5, fewer, np.nan))["balanced"],
        "five_six_regions": experiment.six(five["six"])["balanced"],
        "both_eight": experiment.binary(np.where(paired, eight, np.nan))["balanced"],
        "both_five": experiment.binary(np.where(paired, fewer, np.nan))["balanced"],
        "both_balanced_eight_minus_five": [d / 2 for d in delta] if delta else None,
    }


def score(ledger, replay):
    with Run("0625 compare five codebooks", ["compare"]).stage("compare") as stage:
        inputs = json.loads((HERE / "results.json").read_text())["inputs"]
        assert digest(TABLE) == inputs["decisions_sha256"]
        assert inputs["model_sha256"] == ledger["model_hash"]
        if not replay:
            judge = json.loads((HERE / "judge.json").read_text())
            assert inputs["judge_sha256"] == judge["judges_sha256"]
            save_decisions(predict(judge, ledger, "five"), DECISIONS)
        stage.update(1, 2)
        full, five = (grid(np.loadtxt(p, delimiter=",", skiprows=1), ledger) for p in (TABLE, DECISIONS))
        result = compare(full, five, Experiment(ledger["pins"], N_PER_PIN))
        result["inputs"] = {**inputs, "five_decisions_sha256": digest(DECISIONS)}
        if replay:
            assert result == json.loads((HERE / "five.json").read_text())
        else:
            write(HERE / "five.json", result)
        stage.update(2, 2)
        print(result["five"]["balanced"], result["both_balanced_eight_minus_five"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["decode", "score", "replay"])
    action = parser.parse_args().action
    ledger = json.loads((HERE / "draws.json").read_text())
    if action == "decode":
        decode(ledger)
    else:
        score(ledger, action == "replay")
