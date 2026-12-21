"""Same fixed panels, recipe, recording exclusions and microphone map as 0625."""

import json
import time

import torch

from crowgpt.channel import ChannelBuckets
from crowgpt.progress import Run
from crowgpt.region import SPECIES, Regions
from crowgpt.train import Batcher, Trainer
from joint import (BASE, CHECKPOINT, HERE, JOINT_TOKENS, MICS, PLACES, SPLIT, TYPES,
                   checked_split, digest, token_hashes, write)
from fit import RECIPE, duplicate_groups, panel, score


class JointTrainer(Trainer):
    def __init__(self, split):
        super().__init__(
            JOINT_TOKENS, CHECKPOINT.parent, **RECIPE, channels=ChannelBuckets.load(MICS),
            regions=Regions.load(PLACES), keep_groups=set(split["train"]),
        )
        groups = set(split["val"])
        self.duplicates = duplicate_groups(self.train_batcher, self.val_set, groups)
        self.val_batcher = Batcher(
            self.val_set, self.micro_batch, self.config.block_size, self.device,
            vocabulary=self.vocabulary, channels=self.channels, regions=self.regions,
            keep_groups=groups - self.duplicates, keep_species={SPECIES}, canonical_only=True,
        )
        self.training = panel(self.eval_train_batcher, 87)
        self.validation = panel(self.val_batcher, 86)
        ref = json.loads((BASE / "training.json").read_text())
        assert len(self.duplicates) == ref["duplicate_validation_groups_all_species"]
        assert len(self.val_batcher.usable) == ref["validation_bouts"]
        assert len(self.train_batcher.usable) == ref["train_sequences"]
        assert len(self.eval_train_batcher.usable) == ref["canonical_sequences"]
        assert self.device == "cuda" and self.config.n_codebooks == 8
        assert self.vocabulary.prefix_len == 6 and self.vocabulary.sampled_slots == 2
        assert self.vocabulary.call_types == list(TYPES)
        for i in self.training:
            r = self.train_set.records[i]
            prefix = self.train_batcher.sequence(i)[:6]
            assert prefix[1] == self.vocabulary.calltype_token(r["call_type"])
            assert prefix[2] == self.vocabulary.channel_token(self.channels.assign(r["recording_id"]))
            assert prefix[3] == self.vocabulary.region_token(self.regions.assign(r["recording_id"]))
            assert all(lo <= t < hi for t, (lo, hi) in zip(prefix, self.vocabulary.prefix_slots()))

    def evaluate(self):
        return (score(self, self.eval_train_batcher, self.training),
                score(self, self.val_batcher, self.validation))


def main():
    if CHECKPOINT.exists():
        raise FileExistsError(f"refusing to overwrite {CHECKPOINT}")
    run = Run("0630 field joint generator", ["setup", "train", "full validation"])
    with run.stage("setup") as stage:
        split = checked_split()
        labels = json.loads((HERE / "labels.json").read_text())
        assert labels["split_sha256"] == digest(SPLIT)
        assert labels["inputs"] == token_hashes(JOINT_TOKENS)
        trainer = JointTrainer(split)
        stage.say(f"{len(trainer.train_batcher.usable):,} train sequences on {trainer.device}")
        print("Setup OK", trainer.vocabulary.prefix_slots(), flush=True)
    with run.stage("train") as stage:
        started = time.monotonic()
        stage.update(0, trainer.steps)

        def progress(i, v):
            run.note(f"{i:,} steps, panel validation {v:.4f}")
            print(i, v, stage.run.state["train"]["note"], flush=True)

        history = trainer.run(on_step=stage.update, on_eval=progress)
        seconds = time.monotonic() - started
        stage.say(f"Best panel loss {history['best_val']:.4f}")
    with run.stage("full validation") as stage:
        state = torch.load(CHECKPOINT, map_location=trainer.device, weights_only=False)
        trainer.model.load_state_dict(state["model"])
        assert state["manifest"]["regions"] == list(Regions.names)
        assert state["manifest"]["channels"] == trainer.channels.names
        assert state["manifest"]["call_types"] == list(TYPES)
        assert state["manifest"]["prefix_len"] == state["config"]["prefix_len"] == 6
        assert state["val_loss"] == history["best_val"]
        full = score(trainer, trainer.val_batcher, trainer.val_batcher.usable, stage.update)
        result = {
            "recipe": RECIPE, "parameters": trainer.model.n_params(),
            "train_sequences": len(trainer.train_batcher.usable),
            "canonical_sequences": len(trainer.eval_train_batcher.usable),
            "block_size": trainer.config.block_size, "seconds": round(seconds),
            "selected_step": state["step"], "panel_size": len(trainer.validation),
            "duplicate_validation_groups_all_species": len(trainer.duplicates),
            "validation_bouts": len(trainer.val_batcher.usable), "full_val": full,
            "checkpoint": str(CHECKPOINT.relative_to(HERE.parents[1])),
            "sha256": digest(CHECKPOINT), "split_sha256": digest(SPLIT),
            "labels_sha256": digest(HERE / "labels.json"), **history,
        }
        write(HERE / "training.json", result)
        stage.say(f"Step {state['step']}, full validation {full:.4f}")
        print(f"Best step {state['step']}, full validation {full:.4f}")


if __name__ == "__main__":
    main()
