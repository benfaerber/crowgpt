"""A fresh flat generator. Fixed screened panels select the checkpoint."""

import json
import time
from collections import defaultdict

import numpy as np
import torch

from crowgpt.channel import ChannelBuckets
from crowgpt.progress import Run
from crowgpt.region import SPECIES, Regions
from crowgpt.train import Batcher, Trainer
from study import CHECKPOINT, HERE, MICS, PLACES, SPLIT, TOKENS, digest, split_info, write

RECIPE = dict(
    n_embd=384, n_layer=8, n_head=4, dropout=0.0, steps=60_000,
    learning_rate=0.0006, warmup=200, lr_floor=0.1, batch_size=8,
    sliced_loss=True, bucketed=True, token_budget=12_300,
    eval_every=1_000, patience_steps=60_000, seed=0,
)


def panel(batcher, seed, size=256):
    """One canonical American Crow bout per retained recording group, as in 0086."""
    groups = defaultdict(list)
    for i in batcher.usable:
        row = batcher.dataset.records[i]
        if row["canonical"] and row["species"] == SPECIES:
            groups[row["group_key"]].append(i)
    rng = np.random.default_rng(seed)
    keys = sorted(groups)
    rng.shuffle(keys)
    chosen = [int(rng.choice(groups[g])) for g in keys[:size]]
    assert len(chosen) == size
    return chosen


@torch.no_grad()
def score(trainer, batcher, indices, on_progress=None):
    """Loss on real non-padding tokens, including the entire spliced prefix."""
    was_training = trainer.model.training
    trainer.model.eval()
    total = count = 0
    size = trainer.micro_batch
    by_length = sorted(indices, key=lambda i: batcher.dataset.records[i]["length"])
    for pos in range(0, len(by_length), size):
        seqs = [torch.from_numpy(batcher.sequence(i)) for i in by_length[pos:pos + size]]
        ids = torch.nn.utils.rnn.pad_sequence(seqs, batch_first=True, padding_value=-1).to(trainer.device)
        x, y = ids[:, :-1].clamp_min(0), ids[:, 1:]
        loss = trainer._loss(x, y, weighted=False)
        n = sum(len(seq) - 1 for seq in seqs)
        total += loss.item() * n
        count += n
        if on_progress and (pos % 128 == 0 or pos + size >= len(indices)):
            on_progress(pos + len(seqs), len(indices))
    trainer.model.train(was_training)
    if not np.isfinite(total):
        raise ValueError("nonfinite loss")
    return total / count


class FixedPanels(Trainer):
    def __init__(self, split):
        super().__init__(
            TOKENS, CHECKPOINT.parent, **RECIPE, channels=ChannelBuckets.load(MICS),
            regions=Regions.load(PLACES), keep_groups=set(split["train"]),
        )
        self.val_batcher = Batcher(
            self.val_set, self.micro_batch, self.config.block_size, self.device,
            vocabulary=self.vocabulary, channels=self.channels, regions=self.regions,
            keep_groups=set(split["val"]), keep_species={SPECIES}, canonical_only=True,
        )
        self.training = panel(self.eval_train_batcher, 87)
        self.validation = panel(self.val_batcher, 86)
        assert self.device == "cuda"
        assert self.vocabulary.prefix_len == 5 and self.vocabulary.sampled_slots == 2
        assert self.config.n_codebooks == 8
        assert len(self.train_batcher.usable) == sum(
            r["group_key"] in self.keep_groups for r in self.train_set.records)

    def evaluate(self):
        return (score(self, self.eval_train_batcher, self.training),
                score(self, self.val_batcher, self.validation))


def main():
    if CHECKPOINT.exists():
        raise FileExistsError(f"refusing to overwrite {CHECKPOINT}")
    run = Run("0625 region generator", ["setup", "train", "full validation"])
    with run.stage("setup") as stage:
        split = split_info()
        assert digest(SPLIT) == json.loads((HERE / "counts.json").read_text())["split_sha256"]
        for name, expected in split["inputs"].items():
            path = SPLIT.parent / name if name in (MICS.name, PLACES.name) else TOKENS / name
            assert digest(path) == expected, path
        trainer = FixedPanels(split)
        stage.say(f"{len(trainer.train_batcher.usable):,} train sequences on {trainer.device}")
    with run.stage("train") as stage:
        started = time.monotonic()
        stage.update(0, trainer.steps)
        history = trainer.run(on_step=stage.update,
                              on_eval=lambda i, v: run.note(f"{i:,} steps, panel validation {v:.4f}"))
        seconds = time.monotonic() - started
        stage.say(f"Best panel loss {history['best_val']:.4f}")
    with run.stage("full validation") as stage:
        state = torch.load(CHECKPOINT, map_location=trainer.device, weights_only=False)
        trainer.model.load_state_dict(state["model"])
        assert state["manifest"]["regions"] == list(Regions.names)
        assert state["manifest"]["channels"] == trainer.channels.names
        assert state["manifest"]["prefix_len"] == state["config"]["prefix_len"] == 5
        assert state["val_loss"] == history["best_val"]
        full = score(trainer, trainer.val_batcher, trainer.val_batcher.usable, stage.update)
        result = {
            "recipe": RECIPE, "parameters": trainer.model.n_params(),
            "train_sequences": len(trainer.train_batcher.usable),
            "canonical_sequences": len(trainer.eval_train_batcher.usable),
            "block_size": trainer.config.block_size, "seconds": round(seconds),
            "selected_step": state["step"], "panel_size": len(trainer.validation),
            "validation_bouts": len(trainer.val_batcher.usable), "full_val": full,
            "checkpoint": str(CHECKPOINT.relative_to(HERE.parents[1])),
            "sha256": digest(CHECKPOINT), "split_sha256": digest(SPLIT),
            **history,
        }
        write(HERE / "training.json", result)
        stage.say(f"Step {state['step']}, full validation {full:.4f}")
        print(f"Best step {state['step']}, full validation {full:.4f}")


if __name__ == "__main__":
    main()
