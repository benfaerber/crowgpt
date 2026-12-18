import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0435-recognizing-nest-calls")]
import nest_comparison as nc  # isort: skip

nm = nc.nm
ex = nm.ex
Run = nm.Run
OUT = nm.DATA / "experiments" / HERE.name
CACHE = OUT / "center.npz"

import hashlib

import numpy as np
import soundfile as sf
from scipy import fft

SIZE = 7680
N = 1536
FREQ = fft.rfftfreq(N, 1 / ex.SR)
USE = (FREQ >= 300) & (FREQ <= 10000)
F = FREQ[USE]
WINDOW = np.hanning(N)
CORR = fft.irfft(abs(fft.rfft(WINDOW, n=2 * N)) ** 2)[:N]
CORR /= CORR[0]
LOW = 30
HIGH = 320


def center(y):
    if len(y) < SIZE:
        return None
    i = (len(y) - SIZE) // 2
    return y[i : i + SIZE]


def curves(y):
    """33 overlapping 32 ms frames, 4 ms spacing. Frequency of a correlation peak is only a proxy for pitch."""
    assert len(y) == SIZE
    y = np.asarray(y, np.float64)
    y = (y - y.mean()) / max(y.std(), 1e-12)
    a = np.lib.stride_tricks.sliding_window_view(y, N)[::192]
    a = (a - a.mean(1, keepdims=True)) * WINDOW
    power = abs(fft.rfft(a, n=2 * N, axis=1)) ** 2
    auto = fft.irfft(power, n=2 * N, axis=1)[:, :N]
    z = auto / np.maximum(auto[:, :1], 1e-12) / np.maximum(CORR, 0.01)
    lag = np.argmax(z[:, LOW : HIGH + 1], axis=1) + LOW
    periodicity = np.clip(z[np.arange(len(z)), lag], 0, 1)
    p = power[:, ::2][:, USE] + 1e-10
    amp = p.sum(1)
    mix = p / amp[:, None]
    centroid = mix @ F
    sd = np.sqrt(np.sum(mix * (F - centroid[:, None]) ** 2, axis=1))
    flat = np.log(p).mean(1) - np.log(p.mean(1))
    diff = np.sqrt(((np.sqrt(mix) - np.sqrt(np.roll(mix, 1, axis=0))) ** 2).sum(1))
    diff[0] = diff[1]
    return np.column_stack(
        [
            np.log(ex.SR / lag),
            periodicity,
            np.log(centroid),
            np.log(sd),
            flat,
            np.log(amp / amp.mean()),
            diff,
            *[mix[:, F < cut].sum(1) for cut in (1000, 2000, 4000)],
        ]
    )


def texture(y):
    x = curves(y)
    return np.concatenate(
        (
            x.mean(0),
            x.std(0),
            np.abs(np.diff(x, axis=0)).mean(0),
            np.quantile(x, [0.1, 0.5, 0.9], axis=0).ravel(),
            *(v.mean(0) for v in np.array_split(x, 5)),
        )
    )


def mask(d):
    return (d["kind"] != "-") & (d["end"] - d["start"] >= 160000)


EAR = None


def init():
    global EAR
    EAR = ex.Ear()


def measure(stem, samples):
    rows = []
    with sf.SoundFile(nm.filename(stem)) as tape:
        for i, start, end, ch, gap, digest in samples:
            a = ex.clip(tape, start, end)[:, ch].copy()
            assert hashlib.sha256(a.tobytes()).hexdigest() == digest
            y = center(a)
            assert y is not None and len(y) == SIZE and gap >= 0
            b = ex.clip(tape, gap, gap + 160000)[:, ch]
            rows.append((i, EAR.embed(y), ex.spectral(y), texture(y), texture(b)))
    return rows


def load():
    data = nc.marks()
    with np.load(CACHE, allow_pickle=False) as f:
        ix = mask(data)
        assert np.array_equal(f["index"], np.flatnonzero(ix)) and np.array_equal(
            f["sha"], data["sha"][ix]
        )
        for k in ("clip_ear", "clip_spec", "texture", "bg_texture"):
            assert np.isfinite(f[k]).all()
            data[k] = np.full((len(ix), f[k].shape[1]), np.nan)
            data[k][ix] = f[k]
    data["kind"][~ix] = "-"
    return data
