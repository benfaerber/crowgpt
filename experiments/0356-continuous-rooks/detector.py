"""Date-held-out temporal labeller. Training sees no identities or partner lists."""

from stream import OUT, STEP, folds, read  # isort: skip

import numpy as np
import torch
from scipy.ndimage import convolve1d
from scipy.signal import find_peaks
from torch import nn
from torch.nn import functional as F

CHANNELS = 80
LENGTH = 192
BATCH = 24
STEPS = 1400


def supervision(events, n):
    """Classes are background, target, multi/uncertain and song. Ignore unchecked time."""
    x = np.zeros((n, 3), dtype="f")
    ignore = np.zeros(n, bool)
    for m in events:
        a = max(0, m.start // STEP)
        b = min(n, (m.end + STEP - 1) // STEP)
        if a >= b:
            continue
        if m.name == "Ignore":
            ignore[a:b] = True
            continue
        cls = 1 if m.call else 3 if m.song else 2
        other = x[a:b, 0] > 0
        x[a:b, 0] = np.where(other, 2, cls)
        if m.call:
            x[max(0, a - 2) : a + 2, 1] = 1
            x[max(0, b - 2) : b + 2, 2] = 1
    x[ignore, 0] = -100
    return x


class Mix(nn.Module):
    def __init__(self, dilation):
        super().__init__()
        self.net = nn.Sequential(
            nn.BatchNorm1d(CHANNELS),
            nn.SiLU(),
            nn.Conv1d(CHANNELS, CHANNELS, 3, dilation=dilation, padding=dilation, bias=False),
            nn.BatchNorm1d(CHANNELS),
            nn.SiLU(),
            nn.Dropout1d(0.1),
            nn.Conv1d(CHANNELS, CHANNELS, 1, bias=False),
        )

    def forward(self, x):
        return x + self.net(x)


class Detector(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = nn.Sequential(
            nn.Conv1d(192, CHANNELS, 1, bias=False),
            *(Mix(k) for k in (1, 2, 4, 8, 16, 32)),
            nn.BatchNorm1d(CHANNELS),
            nn.SiLU(),
            nn.Conv1d(CHANNELS, 6, 1),
        )

    def forward(self, x):
        return self.model(x)


class Windows:
    def __init__(self, waves, labels, stems):
        self.locations = []
        self.values = []
        self.targets = []
        self.count = []
        for i, s in enumerate(stems):
            events = labels[s]
            x = waves[s]
            y = supervision(events, len(x))
            self.values.append(x)
            self.targets.append(y)
            self.count.append(len(x) - LENGTH + 1)
            for m in events:
                if m.name != "Ignore":
                    self.locations.append((i, m.start // STEP))
        self.locations = np.array(self.locations)
        self.count = np.asarray(self.count)
        assert min(self.count) > 0

    def batch(self, rng):
        random_n = BATCH // 2
        f = rng.choice(len(self.count), size=random_n, p=self.count / self.count.sum())
        pos = rng.integers(0, self.count[f])
        g, center = self.locations[rng.integers(0, len(self.locations), size=BATCH - random_n)].T
        near = np.clip(center - rng.integers(32, LENGTH - 32, len(g)), 0, self.count[g] - 1)
        starts = list(zip(np.r_[f, g], np.r_[pos, near]))
        x = torch.from_numpy(np.stack([self.values[k][a : a + LENGTH] for k, a in starts]))
        y = torch.from_numpy(np.stack([self.targets[k][a : a + LENGTH] for k, a in starts]))
        # Mild band colour and amplitude drift. Same perturbation through the window.
        tilt = torch.randn(BATCH, 1, 1) * torch.linspace(-0.13, 0.13, 96)
        x[:, :, :96] += tilt + torch.randn(BATCH, 1, 1) * 0.12
        x[:, :, 96:] += tilt * 0.6
        return x.transpose(1, 2).contiguous(), y


def fit(samples, seed, update, steps=STEPS):
    torch.set_num_threads(3)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = Detector().train()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 0.0025, steps, pct_start=0.08)
    cls_weight = torch.tensor([1.0, 1.6, 1.0, 1.0])
    pos_weight = torch.tensor([12.0, 12.0])
    loss_sum = 0.0
    for step in range(1, steps + 1):
        x, target = samples.batch(rng)
        y = target[:, :, 0].long()
        opt.zero_grad(set_to_none=True)
        logits = model(x)
        core = F.cross_entropy(logits[:, :4], y, weight=cls_weight)
        edges = F.binary_cross_entropy_with_logits(
            logits[:, 4:].transpose(1, 2), target[:, :, 1:], pos_weight=pos_weight, reduction="none"
        )
        loss = core + 0.5 * edges[y != -100].mean()
        if not torch.isfinite(loss):
            raise FloatingPointError("Diverged")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        sched.step()
        loss_sum += loss.item()
        if step % 20 == 0:
            update(step, loss_sum / 20)
            loss_sum = 0
    return model.eval()


@torch.inference_mode()
def infer(model, x, chunk=4096):
    """Chunk with overlap greater than the network's receptive half-width."""
    pieces = []
    for i in range(0, len(x), chunk):
        a, b = max(0, i - 80), min(len(x), i + chunk + 80)
        y = model(torch.from_numpy(x[a:b].T.copy())[None, :, :])[0].T
        p = torch.cat([y[:, :4].softmax(1), y[:, 4:].sigmoid()], axis=1)
        pieces.append(p[i - a : i + chunk - a].numpy().copy())
    return np.concatenate(pieces)


def proposals(probs, length, threshold=0.38, peak=0.56):
    """Return half-open intervals in microseconds and peak confidence, no reference times."""
    smooth = convolve1d(probs[:, 1], np.array([0.25, 0.5, 0.25]), mode="nearest")
    edges = np.diff(np.r_[0, (smooth >= threshold).astype(int), 0])
    peaks = find_peaks(probs[:, 4], height=0.55, distance=6)[0]
    rows = []
    for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
        cuts = [a]
        for k in peaks[np.searchsorted(peaks, a + 5) : np.searchsorted(peaks, b - 3)]:
            if k - cuts[-1] < 5 or np.max(probs[k - 3 : k + 1, 5]) < 0.35:
                continue
            boundary = k - 2 + np.argmin(smooth[k - 2 : k + 1])
            if boundary - cuts[-1] >= 4 and smooth[boundary] < 0.78:
                cuts.append(boundary)
        for j, left in enumerate(cuts):
            right = cuts[j + 1] if j + 1 < len(cuts) else b
            value = smooth[left:right].max()
            start = int(left * STEP)
            end = min(length, int(right * STEP))
            if 80000 <= end - start <= 2000000 and value >= peak:
                rows.append((start, end, float(value)))
    return np.asarray(rows, dtype=float).reshape(-1, 3)


def train_folds(labels, stems, stage):
    partition = folds(stems)
    x = {s: read(s) for s in stems}
    for fold in range(4):
        train = [s for s in stems if partition[s] != fold]
        test = [s for s in stems if partition[s] == fold]
        assert not {s[:8] for s in train} & {s[:8] for s in test}
        checkpoint = OUT / "models" / f"fold{fold}.pt"

        def progress(step, loss, fold=fold):
            stage.update(fold * STEPS + step, STEPS * 4, f"fold {fold + 1}, loss {loss:.3f}")

        if not checkpoint.exists():
            samples = Windows(x, {s: labels[s] for s in train}, train)
            model = fit(samples, 3560 + fold, progress)
            tmp = checkpoint.with_suffix(".part")
            torch.save(model.state_dict(), tmp)
            tmp.replace(checkpoint)
            del samples
        model = Detector()
        model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
        model.eval()
        for s in test:
            prob = infer(model, x[s])
            np.save(OUT / "posteriors" / (s + ".npy"), prob)
        stage.update((fold + 1) * STEPS, 4 * STEPS)
        print("Completed fold", fold + 1, len(test), "files", flush=True)
