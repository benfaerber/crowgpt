"""Synthetic overlapping waveforms and a convolutional multi-label listener."""

from wavebank import SR  # isort: skip

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

N = 768
HOP = SR // 100
FRAMES = 144
BATCH = 28
STEPS = 1300
WIDTH = 96


def bank():
    frequency = np.fft.rfftfreq(N, 1 / SR)
    edges = np.geomspace(240, 10800, 98)
    radius = np.maximum(np.diff(edges)[:-1], SR / N)
    weights = np.maximum(0, 1 - np.abs(frequency[:, None] - edges[1:-1]) / radius)
    return torch.from_numpy((weights / weights.sum(0)).astype("f"))


def paint(x, mask, wave, label, left, gain=1.0):
    """Add sound at a given origin. The mask is true on frame centres in the clip."""
    right = left + len(wave)
    a, b = max(0, left), min(len(x), right)
    if b <= a:
        raise ValueError("Sound outside canvas")
    x[a:b] += wave[a - left : b - left] * gain
    mask[label, max(0, round(a / HOP)) : round(b / HOP)] = 1


def ensemble(x, mask, v, u, i, j, rng):
    if i == j:
        raise ValueError("The two training birds must differ")
    # A random relative delay from almost full to slight overlap.
    span = max(1, round(min(len(v), len(u)) * rng.uniform(0.1, 1)))
    gap = len(v) - span
    width = max(len(v), gap + len(u))
    # If the signals are long, keep the overlap and crop outer ends.
    start = rng.integers(0, len(x) - width + 1) if width <= len(x) else len(x) // 2 - gap - span // 2
    shift = rng.uniform(-10, 10)
    paint(x, mask, v, i, start)
    paint(x, mask, u, j, start + gap, gain=rng.choice([-1, 1]) * 10 ** (shift / 20))


class Batch:
    def __init__(self, waves, labels, training, n, mixed):
        self.n = n
        self.sources = [[waves[k] for k in np.flatnonzero(training & (labels == i))] for i in range(n)]
        count = np.asarray([len(t) for t in self.sources])
        if np.count_nonzero(count) < 2:
            raise ValueError("No pairable voices")
        self.prob = count**0.25
        self.prob /= self.prob.sum()
        self.mixed = mixed

    def sound(self, k, rng):
        pool = self.sources[k]
        return pool[rng.integers(len(pool))]

    def draw(self, rng, size=BATCH):
        x = np.zeros((size, FRAMES * HOP), "f")
        target = np.zeros((size, self.n, FRAMES), "f")
        choices = rng.choice(self.n, p=self.prob, size=(size, 2))
        for k, (i, j) in enumerate(choices):
            v = self.sound(i, rng)
            if self.mixed and rng.random() < 0.8:
                while j == i:
                    j = rng.choice(self.n, p=self.prob)
                ensemble(x[k], target[k], v, self.sound(j, rng), i, j, rng)
            else:
                margin = x.shape[1] - len(v)
                left = rng.integers(0, margin + 1) if margin >= 0 else margin // 2
                paint(x[k], target[k], v, i, left)
        return torch.from_numpy(x), torch.from_numpy(target)


class Block(nn.Module):
    def __init__(self, dilation):
        super().__init__()
        self.body = nn.Sequential(
            nn.BatchNorm1d(WIDTH),
            nn.SiLU(),
            nn.Conv1d(WIDTH, WIDTH, 3, dilation=dilation, padding=dilation, bias=False),
            nn.BatchNorm1d(WIDTH),
            nn.SiLU(),
            nn.Dropout1d(0.12),
            nn.Conv1d(WIDTH, WIDTH, 1, bias=False),
        )

    def forward(self, x):
        return x + self.body(x)


class Listener(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.register_buffer("window", torch.hann_window(N))
        self.register_buffer("filterbank", bank())
        self.trunk = nn.Sequential(
            nn.Conv1d(96, WIDTH, 3, padding=1, bias=False),
            *(Block(k) for k in (1, 2, 4, 8, 2)),
            nn.BatchNorm1d(WIDTH),
            nn.SiLU(),
            nn.Conv1d(WIDTH, n, 1),
        )

    def spectra(self, x):
        padded = F.pad(x, ((N - HOP) // 2,) * 2)
        z = torch.stft(padded, N, hop_length=HOP, window=self.window, center=False, return_complex=True)
        power = (z.real.square() + z.imag.square()).transpose(1, 2) @ self.filterbank
        level = 10 * torch.log10(power + 1e-12)
        db = level - level.amax((1, 2), keepdim=True)
        if self.training:
            # Smooth colour shift and random narrow missing bands.
            colour = F.interpolate(torch.randn(len(x), 1, 6), size=96, mode="linear", align_corners=True)
            db = db + colour * 2.5
            j = torch.randint(0, 96, (len(x), 1, 1))
            hole = (torch.arange(96) - j).abs() < torch.randint(0, 5, (len(x), 1, 1))
            db = db.masked_fill(hole, -60.0)
        return ((db.clamp(-60, 0) + 60) / 20).transpose(1, 2).contiguous()

    def forward(self, x):
        z = self.trunk(self.spectra(x))
        # A short overlapping component may be informative for only a few frames.
        logits = torch.logsumexp(z, dim=2) - np.log(z.shape[2])
        return logits, z


def fit(samples, seed, progress, steps=STEPS):
    torch.set_num_threads(3)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = Listener(samples.n).train()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.015)
    schedule = torch.optim.lr_scheduler.OneCycleLR(opt, 0.003, steps, pct_start=0.08)
    history = []
    for step in range(1, steps + 1):
        x, t = samples.draw(rng)
        opt.zero_grad(set_to_none=True)
        clip, frames = model(x)
        whole = F.binary_cross_entropy_with_logits(clip, t.amax(2), pos_weight=torch.tensor(3.0))
        local = F.binary_cross_entropy_with_logits(frames, t, pos_weight=torch.tensor(8.0))
        loss = whole + local * 0.6
        if not torch.isfinite(loss):
            raise FloatingPointError("Diverged")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 3.0)
        opt.step()
        schedule.step()
        history.append(loss.item())
        if step % 25 == 0:
            progress(step, float(np.mean(history[-25:])))
    return model.eval()


@torch.inference_mode()
def predict(model, waves):
    """Centre a single clip. Never truncate a test voice."""
    out = [None] * len(waves)
    lengths = np.array(
        [max(FRAMES * HOP, ((len(v) + 24 * HOP - 1) // (24 * HOP)) * 24 * HOP) for v in waves]
    )
    for length in np.unique(lengths):
        ids = np.flatnonzero(lengths == length)
        for k in range(0, len(ids), 32):
            batch = ids[k : k + 32]
            x = np.zeros((len(batch), length), dtype="f")
            for j, index in enumerate(batch):
                v = waves[index]
                at = (length - len(v)) // 2
                x[j, at : at + len(v)] = v
            logits, _ = model(torch.from_numpy(x))
            for i, p in zip(batch, logits.sigmoid().numpy()):
                out[i] = p
    return np.vstack(out)
