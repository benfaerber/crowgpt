"""Joint detector for a strict two-name group, irrespective of identities."""

from twotimes import OUT, args, splits, target, is_pair  # isort: skip

import numpy as np
import torch
from crowgpt.progress import Run
from detector import CHANNELS, Mix, proposals
from held import atomic
from rooks import load
from stream import STEP
from torch import nn
from torch.nn import functional as F

LENGTH = 160
BATCH = 24
STEPS = 1800


class Windows:
    def __init__(self, stems, features, groups, files):
        self.items = []
        self.length = []
        locations = []
        pairs = []
        for k, s in enumerate(stems):
            year = int(s[:4])
            x = features[s]
            marks = files[year][s]
            g = groups[year]
            self.items.append((x, target(g, marks, len(x))))
            self.length.append(len(x) - LENGTH + 1)
            for m in marks:
                if m.name == "Ignore":
                    continue
                loc = (k, m.start // STEP)
                locations.append(loc)
                if is_pair(g, m):
                    pairs.append(loc)
        self.all = np.asarray(locations)
        self.pairs = np.asarray(pairs)
        self.n = np.asarray(self.length)
        assert min(self.length) > 0 and len(pairs) > 0

    def draw(self, rng):
        i = rng.choice(len(self.n), size=9, p=self.n / self.n.sum())
        j = rng.integers(0, self.n[i])
        origins = list(zip(i, j))
        for points, num in [(self.all, 9), (self.pairs, 6)]:
            f, t = points[rng.integers(0, len(points), num)].T
            origins.extend(zip(f, np.clip(t - rng.integers(28, LENGTH - 28, len(f)), 0, self.n[f] - 1)))
        assert len(origins) == BATCH
        x, y = [
            torch.from_numpy(np.stack([self.items[k][col][t : t + LENGTH] for k, t in origins]))
            for col in (0, 1)
        ]
        colour = F.interpolate(torch.randn(BATCH, 1, 5), size=96, mode="linear", align_corners=True)
        x[:, :, :96] += colour * 0.12 + torch.randn(BATCH, 1, 1) * 0.12
        x[:, :, 96:] += colour * 0.07
        return x.transpose(1, 2).contiguous(), y


def network():
    return nn.Sequential(
        nn.Conv1d(192, CHANNELS, 1, bias=False),
        *(Mix(d) for d in (1, 2, 4, 8, 16, 16, 4)),
        nn.BatchNorm1d(CHANNELS),
        nn.SiLU(),
        nn.Conv1d(CHANNELS, 8, 1),
    )


def fit(windows, k, stage, steps=STEPS):
    seed = 3690 + k
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = network().train()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.02)
    schedule = torch.optim.lr_scheduler.OneCycleLR(opt, 0.0025, steps, pct_start=0.1)
    weight = torch.tensor([1.0, 1.0, 1.3, 1.0, 1.0, 1.0])
    pos = torch.tensor([16.0, 16.0])
    accum = []
    for j in range(1, steps + 1):
        x, t = windows.draw(rng)
        z = model(x)
        y = t[:, :, 0].long()
        core = F.cross_entropy(z[:, :6], y, weight=weight)
        edge = F.binary_cross_entropy_with_logits(
            z[:, 6:].transpose(1, 2), t[:, :, 1:].float(), pos_weight=pos, reduction="none"
        )[y != -100]
        loss = core + 0.4 * edge.mean()
        if not torch.isfinite(loss):
            raise ArithmeticError("Nonfinite loss")
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        schedule.step()
        accum.append(loss.item())
        if j % 25 == 0:
            stage.update(k * steps + j, 4 * steps, f"fold {k + 1}, loss {np.mean(accum[-25:]):.3f}")
    return model.eval()


@torch.inference_mode()
def infer(model, x, chunk=4096):
    rows = []
    for j in range(0, len(x), chunk):
        left = max(0, j - 64)
        v = torch.from_numpy(x[left : j + chunk + 64].T.copy())[None]
        logits = model(v)[0].T
        p = torch.cat([logits[:, :6].softmax(1), logits[:, 6:].sigmoid()], 1)
        rows.append(p[j - left : j - left + chunk].numpy().copy())
    result = np.concatenate(rows)
    np.testing.assert_allclose(result[:, :6].sum(1), 1, atol=1e-5)
    assert result.shape == (len(x), 8)
    return result


def intervals(prob, length):
    # Reuse the original rise/valley logic with the two-name and edge channels.
    spans = proposals(prob[:, [0, 2, 3, 5, 6, 7]], length, 0.25, 0.43)
    return spans[spans[:, 1] - spans[:, 0] >= 120000]


def weights(k):
    return OUT / f"groups-{k}.pt"


def restore(k):
    model = network()
    model.load_state_dict(torch.load(weights(k), map_location="cpu", weights_only=True))
    return model.eval()


def main():
    batch = args()
    (batch.dest / "prob").mkdir(parents=True, exist_ok=True)
    (batch.dest / "spans").mkdir(exist_ok=True)
    torch.set_num_threads(3)
    title = "0369 Locate two voices " + batch.dest.name
    run = Run(title, ["train", "detect"] if batch.dev else ["detect"])
    lengths = batch.lengths()
    features = {s: batch.frames(s) for s in batch.stems}
    if batch.dev:
        files, groups = load()
        with run.stage("train") as stage:
            for k, enrolled, _ in splits(batch):
                if not weights(k).exists():
                    windows = Windows(enrolled, features, groups, files)
                    model = fit(windows, k, stage)
                    temp = weights(k).with_suffix(".part")
                    torch.save(model.state_dict(), temp)
                    temp.replace(weights(k))
                    del windows
                stage.update((k + 1) * STEPS, STEPS * 4)
    with run.stage("detect") as stage:
        models = {k: restore(k) for k in range(4)}
        tests = list(splits(batch))
        count = 0
        for i, s in enumerate(batch.stems):
            use = [m for m, _, test in tests if s in test]
            assert len(use) == (1 if batch.dev else 4)
            prob = np.mean([infer(models[k], features[s]) for k in use], axis=0)
            spans = intervals(prob, lengths[s])
            atomic(batch.dest / "prob" / (s + ".npy"), prob)
            atomic(batch.dest / "spans" / (s + ".npy"), spans)
            count += len(spans)
            stage.update(i + 1, len(batch.stems), str(count) + " proposals")
        print(len(batch.stems), "files", count, "proposals")


if __name__ == "__main__":
    main()
