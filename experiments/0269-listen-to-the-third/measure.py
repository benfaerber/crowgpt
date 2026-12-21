"""Measure five changes at a supplied onset and check suffix independence."""

import numpy as np
from prefix import (
    HZ,
    LIMIT,
    OUT,
    by,
    candidates,
    clock,
    contour,
    locate,
    read_native,
    samples,
    timing,
)

# isort: split
from marked import Run, save


def fragment(y, sr, start):
    end = samples(start + LIMIT, sr)
    a = y[end - round(0.12 * sr) : end]
    assert len(a) == round(0.12 * sr)
    n = round(sr * 0.025)
    idx = samples(np.arange(20), sr)
    if idx[-1] + n > len(a):
        idx[-1] = len(a) - n
    frames = a[idx[:, None] + np.arange(n)] * np.hanning(n)
    fft_size = round(sr / 20)
    v = np.abs(np.fft.rfft(frames, n=fft_size)) ** 2
    # 20 Hz resolution on the zero-padded grid, five bins per band.
    assert abs(sr / fft_size - 20) < 0.01
    p = v[:, 20:250].reshape(len(v), 46, 5).sum(axis=2)
    totals = p.sum(axis=1)
    level = 10 * np.log10(totals.mean() + 1e-20)
    rise = 10 * np.log10((totals[10:].mean() + 1e-20) / (totals[:10].mean() + 1e-20))
    mass = p.sum(axis=0) + 1e-20
    mass /= mass.sum()
    centroid = mass @ np.log2(np.arange(450, 5000, 100))
    entropy = -mass @ np.log2(mass)
    return np.array([level, rise, centroid, entropy]), np.sqrt(mass)


def measure(y, sr, edges, lag):
    t = edges[::2] + lag
    f = [fragment(y, sr, start) for start in t]
    a, s = zip(*f, strict=True)
    d = a[-1] - (a[0] + a[1]) / 2
    distance = 1 - s[-1] @ ((s[0] + s[1]) / 2)
    return np.r_[d, distance]


def extract():
    files = candidates()
    groups = by(files, "ref")
    kept = []
    with Run("0269 Third-call sound", ["erase suffix"]).stage("erase suffix") as st:
        for j, (ref, fs) in enumerate(groups.items()):
            y, sr = read_native(ref)
            db = contour(y, sr)
            for f in fs:
                b = clock(f)
                z = locate(b, db)
                if z is None:
                    continue
                lag, score = z
                cut = int(samples(b[-1] + lag + LIMIT, sr))
                assert 0 < cut <= len(y)
                h = measure(y, sr, b, lag)
                prefix = y[:cut].copy()
                assert locate(b, contour(prefix, sr)) == z
                assert np.array_equal(h, measure(prefix, sr, b, lag))
                kept.append(
                    {
                        "who": f["who"],
                        "ref": ref,
                        "file": f["file"],
                        "t": timing(f),
                        "x": h,
                        "score": score,
                        "lag": lag / HZ,
                        "cut": cut,
                        "rate": sr,
                    }
                )
            st.update(j + 1, len(groups))
    assert len(kept) == 291 and np.isfinite([v["x"] for v in kept]).all()
    save(OUT / "prefix.json", kept)
    print(len(files), len(kept), len(by(kept, "who")), len(by(kept, "ref")))


if __name__ == "__main__":
    extract()
