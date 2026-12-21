"""Acoustic periodicity and broad spectral features at a fixed time scale."""

import pickle
import sys
from pathlib import Path

import numpy as np
from scipy.fft import irfft, rfft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0178-tempo-and-identity"))
import itertools

from identity import DATA, F, original

OUT = DATA / HERE.name
WINDOW = np.hanning(768).astype("f")
BINS = np.fft.rfftfreq(2048, 1 / 16000)


def patches(y, spans):
    signal = np.pad(y, (384, 384))
    frames = np.lib.stride_tricks.sliding_window_view(signal, 768)[::160]
    # Center the window inside the event, avoiding the rise and decay boundaries.
    indices = [np.arange(a + 3, b - 2, dtype=int) for a, b in spans]
    q = abs(rfft(frames[np.concatenate(indices)] * WINDOW, 2048, axis=1)) ** 2
    q[:, (BINS < 250) | (BINS > 5000)] = 0
    energy = q.sum(1)
    q /= np.maximum(energy[:, None], 1e-12)
    ac = irfft(q, n=2048, axis=1)[:, 18:90] * 2048
    freq = 16000 / (ac.argmax(1) + 18)
    salience = ac.max(1)
    # Last full band ends just below 5 kHz.
    bands = np.log(q[:, 32:640].reshape(len(q), 19, 32).sum(2) + 1e-6)
    pieces = []
    start = 0
    for idx in indices:
        keep = energy[start : start + len(idx)].argsort()[-9:] + start
        start += len(idx)

        def pool(x, keep=keep):
            return np.r_[x[keep].mean(axis=0), x[keep].std(axis=0)]

        pieces.append(
            {
                "lags": pool(ac),
                "spectrum": pool(bands),
                "pitch": pool(freq),
                "strength": pool(salience),
                "fundamental": [np.median(freq[keep])],
            }
        )
    return {k: np.median([r[k] for r in pieces], axis=0) for k in pieces[0]}


def compute(src, r):
    y = F.load(src)
    spans = r["spans"]
    p = patches(y, spans)
    # Match the number of sampled windows, from quiet portions of the file.
    env = F.detect(F.power(y))[0]
    tot = min(len(spans), 20)
    edges = np.linspace(0, len(env) - 15, tot + 1).astype(int)
    quiet = []
    for a, b in itertools.pairwise(edges):
        v = np.convolve(env[a : b + 14], np.ones(14), "valid")
        u = a + np.argmin(v)
        quiet.append((u, u + 14))
    bg = patches(y, quiet)
    return p | {
        "noise": bg["lags"],
        "background": bg["spectrum"],
        "old": r["voice"],
        "oldbg": r["bg"],
        "duration": [np.diff(np.asarray(spans), axis=1).mean()],
        "count": [len(spans)],
    }


def prepare():
    src = {r["id"]: r for r in F.solo()}
    data = {}
    rows = original()
    with F.Run("0179 periodicity", ["notes"]).stage("notes") as stage:
        for i, r in enumerate(rows, 1):
            if "spans" in r:
                data[r["id"]] = compute(src[r["id"]], r)
            if i % 25 == 0 or i == len(rows):
                stage.update(i, len(rows))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "features.pkl").write_bytes(pickle.dumps(data))
    return data


def features():
    return pickle.loads((OUT / "features.pkl").read_bytes())


if __name__ == "__main__":
    prepare()
