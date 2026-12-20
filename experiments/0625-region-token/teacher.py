"""Does knowing a real bout's region help predict its audio? See DIAGNOSTICS.md."""

import json
import sys
from collections import defaultdict

import numpy as np
import soxr
import torch
import torch.nn.functional as F

from crowgpt.channel import ChannelBuckets
from crowgpt.codec import HOP as CODEC_HOP
from crowgpt.progress import Run
from crowgpt.region import REGIONS, SPECIES, Regions
from crowgpt.sample import Sampler
from crowgpt.sliced import LegalSlices
from crowgpt.tokens import TokenDataset
from crowgpt.train import Batcher, require_device
from hear import HOP, RATE, SR, CallFinder, Loudness, quiet_frames
from region_contrasts import DRAWS, E, W, interval
from study import (
    ARMS, CHECKPOINT, HERE, MICS, PLACES, SEED, SPLIT, TOKENS, WORK, digest, split_info, write,
)

sys.path.insert(0, str(HERE.parent / "0331-regional-voices"))
from hexvoices import Recordings  # noqa: E402

FPS = RATE / CODEC_HOP


class AudioBits:
    """One pass per bout, seven prefixes, first five stages scored, all eight supplied."""

    def __init__(self, sampler):
        self.model, self.vocab = sampler.model, sampler.vocabulary
        self.p, self.k = self.vocab.prefix_len, self.vocab.n_codebooks
        self.region_slot = self.p - self.vocab.sampled_slots - 1
        self.labels = torch.tensor([self.vocab.region_token(a) for a in ARMS], device=sampler.device)
        legal = LegalSlices(sampler.legal)
        self.heads = [(legal.local[n], self.model.head.weight[legal.ids[n]])
                      for n in legal.class_of[self.p:self.p + 5].tolist()]

    def __call__(self, sequence):
        assert sequence[-1] == self.vocab.eos and (len(sequence) - self.p - 1) % self.k == 0
        ids = torch.as_tensor(sequence, device=self.labels.device).repeat(len(ARMS), 1)
        ids[:, self.region_slot] = self.labels
        # The hidden state at the duration token predicts the first audio token.
        hidden = self.model.hidden(ids[:, :-2])[:, self.p - 1:]
        targets = ids[:, self.p:-1]
        stages = []
        for i, (lookup, weight) in enumerate(self.heads):
            logits = hidden[:, i::self.k] @ weight.T
            wanted = lookup[targets[:, i::self.k]]
            loss = F.cross_entropy(logits.transpose(1, 2), wanted, reduction="none")
            stages.append(loss)
        return torch.stack(stages).double().sum(0).cpu().numpy() / np.log(2)


def sounds(expected):
    for path in sorted((WORK / "real").glob("*.npz")):
        with np.load(path) as part:
            assert part["split_hash"].item() == expected
            pieces = np.split(part["audio"], np.cumsum(part["lengths"])[:-1])
            yield from zip(part["ids"], pieces, strict=True)


def sequences(sampler, split):
    regions, mics = Regions.load(PLACES), ChannelBuckets.load(MICS)
    assert all(digest(p) == split["inputs"][p.name] for p in (PLACES, MICS))
    for name in ("train", "val", "test"):
        store = TokenDataset(TOKENS, name)
        batcher = Batcher(store, 1, sampler.config.block_size, sampler.device,
                          channels=mics, regions=regions, vocabulary=sampler.vocabulary,
                          canonical_only=True, keep_species={SPECIES})
        for i in batcher.usable:
            key = store.records[i]["recording_id"]
            if key in split["real_check"]:
                yield split["real_check"][key], REGIONS.index(regions.assign(key)), batcher.sequence(i)


def parts(sound):
    """Approximate time alignment by codec frame centre. Ignore incomplete 10 ms bins."""
    y = soxr.resample(sound, RATE, SR)
    levels = Loudness(y)
    calls = CallFinder().find(levels)
    quiet = quiet_frames(y, levels, calls)
    voice = np.zeros_like(quiet)
    for c in calls:
        if c.isolated:
            voice[c.start:c.stop] = True
    assert not (voice & quiet).any()
    index = ((np.arange(len(sound) // CODEC_HOP) + .5) * (SR / HOP) / FPS).astype(int)
    return {"whole": np.ones(len(index), dtype=bool), "isolated": np.r_[voice, False][index],
            "quiet": np.r_[quiet, False][index]}


def summary(rows, draws=DRAWS):
    """Average bouts within person and region, then resample whole people."""
    people = {key: i for i, key in enumerate(sorted({person for person, _, _ in rows}))}
    totals = np.zeros((len(REGIONS), len(people), 3))
    counts = np.zeros(totals.shape[:2] + (1,))
    for person, true, bits in rows:
        advantage = bits[E].mean() - bits[W].mean()
        totals[true, people[person]] += [
            np.delete(bits[:-1], true).mean() - bits[true], bits[-1] - bits[true],
            advantage if true in W else -advantage,
        ]
        counts[true, people[person]] += 1
    means = totals / np.maximum(counts, 1)
    rng = np.random.default_rng(SEED)
    n = len(people)
    weights = np.vstack([np.ones(n), rng.multinomial(n, np.full(n, 1 / n), size=draws)])
    with np.errstate(invalid="ignore"):
        by_region = (weights @ means) / (weights @ (counts > 0))
    by_side = (by_region[W, :, 2].mean(0) + by_region[E, :, 2].mean(0)) / 2
    return {
        "bouts": len(rows), "people": n,
        "true_vs_other_named": interval(by_region[:, :, 0].mean(0)),
        "true_vs_unknown": interval(by_region[:, :, 1].mean(0)),
        "same_side_vs_opposite": interval(by_side),
        "per_region_vs_other_named": {a: interval(by_region[i, :, 0]) for i, a in enumerate(REGIONS)},
    }


@torch.inference_mode()
def main():
    run = Run("0625 region prediction on real audio", ["load", "predict", "summarise"])
    with run.stage("load") as stage:
        fit = json.loads((HERE / "training.json").read_text())
        check = json.loads((HERE / "judge.json").read_text())
        assert digest(SPLIT) == fit["split_sha256"] == check["split_sha256"]
        assert digest(CHECKPOINT) == fit["sha256"]
        table = Recordings()
        people = dict(zip(table.ids, table.person))
        sampler = Sampler(CHECKPOINT, device=require_device(), decoder_state="finetuned")
        score = AudioBits(sampler)
        stage.say(f"{check['real_bouts']} independent bouts at {FPS:g} frames/s")
    observations = defaultdict(list)
    with run.stage("predict") as stage:
        seqs = sequences(sampler, split_info())
        audio = sounds(fit["split_sha256"])
        for i, ((rid, true, sequence), (key, sound)) in enumerate(zip(seqs, audio, strict=True), 1):
            assert rid == key and sequence[score.region_slot] == sampler.vocabulary.region_token(ARMS[true])
            bits = score(sequence)
            assert bits.shape == (len(ARMS), len(sound) // CODEC_HOP) and np.isfinite(bits).all()
            for name, mask in parts(sound).items():
                if mask.any():
                    observations[name].append((people[rid], true, bits[:, mask].mean(1) * FPS))
            if i % 25 == 0 or i == check["real_bouts"]:
                stage.update(i, check["real_bouts"])
        assert len(observations["whole"]) == check["real_bouts"]
        assert len(observations["isolated"]) == check["with_calls"]
    with run.stage("summarise") as stage:
        result = {"model_sha256": fit["sha256"], "split_sha256": fit["split_sha256"],
                  "units": "bits saved per second on the first five codebooks", "resamples": DRAWS}
        for name, rows in observations.items():
            result[name] = summary(rows)
            print(name, result[name]["true_vs_other_named"], result[name]["same_side_vs_opposite"])
        write(HERE / "teacher.json", result)
        stage.say("Resampled people within the independent check")


if __name__ == "__main__":
    main()
