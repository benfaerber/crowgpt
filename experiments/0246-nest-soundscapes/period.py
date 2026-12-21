"""Independent period estimate by normalized autocorrelation in 35 ms frames."""

import numpy as np
from micro import RATE
from nest import SR, channel
from scipy.fft import irfft, rfft
from scipy.signal import butter, resample_poly, sosfiltfilt

FS = 12000
HOP = FS // RATE
LEN = 420
EDGE = LEN // 2
LAGS = np.arange(13, 70)
BAND = butter(4, [650, 4350], fs=FS, btype="bandpass", output="sos")
SMALL = (LAGS >= 29) & (LAGS <= 49)


def measure(s, ix):
    a = max(int(ix[0]) - RATE // 2, 0)
    b = int(ix[-1]) + RATE // 2
    y = resample_poly(s[a * (SR // RATE) : b * (SR // RATE)], 1, SR // FS)
    y = np.pad(sosfiltfilt(BAND, y), EDGE)
    x = np.lib.stride_tricks.sliding_window_view(y, LEN)[(ix - a) * HOP]
    f = rfft(x, n=512)
    q = irfft(f * np.conj(f), n=512)[:, LAGS]
    w = np.pad(np.cumsum(x**2, axis=1), ((0, 0), (1, 0)))
    den = np.sqrt(w[:, LEN - LAGS] * np.maximum(0, w[:, -1, None] - w[:, LAGS]))
    u = np.divide(q, den, out=np.zeros_like(q), where=den > 1e-11)
    local = (u[:, 1:-1] > u[:, :-2]) & (u[:, 1:-1] >= u[:, 2:])
    v = np.where(np.pad(local, ((0, 0), (1, 1))), u, -1)
    best = v.max(1, keepdims=True)
    j = np.argmax(v >= 0.88 * best, axis=1)
    j2 = np.argmax(np.where(SMALL, v, -1), axis=1)

    def peak(j):
        i = np.arange(len(j))
        good = v[i, j] >= 0.4
        j = np.clip(j, 1, len(LAGS) - 2)
        a, b, c = u[i, j - 1], u[i, j], u[i, j + 1]
        dx = np.clip(0.5 * (c - a) / np.maximum(2 * b - a - c, 1e-10), -0.5, 0.5)
        p = FS / (LAGS[j] + dx)
        if good.sum() < 5:
            return np.nan
        return np.median(p[good])

    return peak(j2), peak(j)


def periods(k, g):
    s = np.load(channel(k), mmap_mode="r")
    return np.array([measure(s, ix) for ix in g]).reshape(-1, 2).T
