"""Harmonic-template fit and energy by band every 5 ms of original sound."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from nest import HERE, OUT, SR, Run, channel

sys.path.insert(0, str(HERE.parent / "0250-at-bill-contact"))
import itertools

from warble import BINS, COMB, F0, RATE, spectrum

SEC = 30
BANDS = [200, 500, 800, 1100, 1800, 2700, 4100, 5200]


def micro(y):
    a = spectrum(y)
    band = (BINS >= 500) & (BINS <= 5000)
    x = a**0.65
    q = x @ COMB
    i = np.argmax(q, axis=1)
    v = q[np.arange(len(q)), i]
    den = np.linalg.norm(x[:, band], axis=1) + 1e-10
    hz = F0[i]
    w = np.clip(np.rint(hz / 25).astype(int), 1, len(BINS) - 2)
    order = np.arange(1, 10)
    ix = np.rint(hz[:, None] * order / 25).astype(int)
    h = np.take_along_axis(a, ix, 1)
    return {
        "e": np.stack(
            [
                np.sum(a[:, (BINS >= b) & (BINS < c)] ** 2, 1)
                for b, c in itertools.pairwise(BANDS)
            ],
            1,
        ),
        "h": h**2,
        "pitch": hz.astype("f"),
        "conf": v / den,
        "comb": v,
        "first": a[np.arange(len(w)), w],
    }


def part(job):
    k, t, stop = job
    y = np.load(channel(k), mmap_mode="r")
    p = 0 if not t else 1
    z = y[(t - p) * SR : (t + SEC + 1) * SR]
    return {s: a[p * RATE : p * RATE + stop] for s, a in micro(z).items()}


def trace(k):
    if k == 2:
        assert (HERE / "LOCK.md").is_file()
    path = OUT / f"trace{k}.npz"
    n = len(np.load(channel(k), mmap_mode="r")) * RATE // SR
    if not path.exists():
        jobs = [
            (k, t, min(SEC * RATE, n - t * RATE))
            for t in range(0, (n + RATE - 1) // RATE, SEC)
        ]
        with (
            Run(f"0246 harmonic tracking {k}", ["extract"]).stage("extract") as stage,
            ProcessPoolExecutor(4) as pool,
        ):
            blocks = []
            for i, r in enumerate(pool.map(part, jobs)):
                blocks.append(r)
                if i % 5 == 0 or i == len(jobs) - 1:
                    stage.update(i + 1, len(jobs))
        g = {s: np.concatenate([r[s] for r in blocks]) for s in blocks[0]}
        assert all(len(v) == n and np.isfinite(v).all() for v in g.values())
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, **g)
        tmp.replace(path)
    return dict(np.load(path)) | {"t": np.arange(n) / RATE}


if __name__ == "__main__":
    trace(int(sys.argv[1]))
