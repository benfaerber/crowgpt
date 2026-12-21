"""Find shared audio across codecs or crops. All identifiers stay in data/."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.signal import butter, correlate, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0222-which-are-rattles"))

from ratings import graded

# isort: split
from archive import SR, F, audio, catalog, index, save
from reporting import selected

OUT = F.DATA / "experiments" / HERE.name
HP = butter(3, [500, 6500], btype="bandpass", fs=SR, output="sos")
STEP = 64
WIDTH = 128
SPAN = STEP * WIDTH


__all__ = ["band", "env", "graded", "main", "match", "norms", "refs", "search"]


def band(r):
    return sosfilt(HP, audio(r)).astype("f")


def env(y):
    return np.sqrt(
        np.mean(y[: len(y) // STEP * STEP].reshape(-1, STEP) ** 2, 1)
    ).astype("d")


def norms(x, length):
    z = np.r_[0, np.cumsum(x * x, dtype="d")]
    v = np.r_[0, np.cumsum(x, dtype="d")]
    return np.sqrt(
        np.maximum(
            z[length:] - z[:-length] - (v[length:] - v[:-length]) ** 2 / length, 1.0e-16
        )
    )


def refs(src, rows):
    peaks = []
    waves = []
    for r in rows:
        a = band(src[r["id"]])
        t = r["train"]
        at = max(0, min(len(a) - SPAN, 16 * (t["first"] + t["last"]) - SPAN // 2))
        at = at // STEP * STEP
        block = a[at : at + SPAN]
        assert len(block) == SPAN
        waves.append(block)
        peaks.append(env(block))
    m = np.stack(peaks).T.copy(order="C")
    m -= m.mean(0)
    return (m / np.linalg.norm(m, axis=0)).astype("f"), waves


def match(a, b, at):
    # Align to individual samples within 36 ms. Validate the four quarters.
    z = b[max(0, at - 576) : at + SPAN + 576].astype("d")
    if len(z) < SPAN:
        return 0.0, 0
    q = a.astype("d")
    q -= q.mean()
    v = correlate(z, q, "valid", method="fft") / norms(z, SPAN) / np.linalg.norm(q)
    k = np.argmax(abs(v))
    x = q.reshape(4, -1)
    y = z[k : k + SPAN].reshape(4, -1)
    x = x - x.mean(1, keepdims=True)
    y = y - y.mean(1, keepdims=True)
    r = (x * y).sum(1) / (np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1) + 1e-18)
    return float(abs(v[k])), int(np.sum(np.sign(v[k]) * r > 0.5))


def search(r):
    b = band(r)
    h = env(b)
    if len(h) < WIDTH:
        return []
    # Normalization after the dot product avoids a copy of the sliding array.
    top = np.zeros(len(IDS))
    pos = np.zeros(len(IDS), int)
    windows = sliding_window_view(h, WIDTH)
    for i in range(0, len(windows), 4096):
        x = windows[i : i + 4096].astype("f", order="C")
        x -= x.mean(1, keepdims=True)
        scale = np.maximum(np.sqrt(np.einsum("ij,ij->i", x, x)), 1.0e-8)
        d = (x @ M) / scale[:, None]
        assert np.max(d) < 1.001
        j = np.argmax(d, axis=0)
        c = d[j, np.arange(len(j))]
        pos[c > top] = i + j[c > top]
        top = np.maximum(top, c)
    out = []
    for i in np.flatnonzero(top > 0.78):
        a = IDS[i]
        # Validate around the best lag. A near-periodic signal may also
        # give a local maximum one or two pulses away.
        rho, ok = match(WAVES[i], b, int(pos[i]) * STEP)
        if top[i] > 0.86 and rho < 0.65:
            for step in [-32, -16, 16, 32]:
                lag = int(pos[i]) + step
                if lag >= 0 and lag < len(windows):
                    rho, ok = max((rho, ok), match(WAVES[i], b, lag * STEP))
        out.append(
            {
                "a": a,
                "b": r["id"],
                "prior": r["prior"],
                "envelope": float(top[i]),
                "wave": rho,
                "quarters": ok,
                "linked": bool((rho >= 0.65 and ok >= 2) or top[i] >= 0.965),
            }
        )
    return out


def main():
    global IDS, M, WAVES
    OUT.mkdir(exist_ok=True, parents=True)
    src = {r["id"]: r for r in catalog()}
    targets = selected(index())
    IDS = [r["id"] for r in targets]
    jobs = [src[i] for i in IDS] + [r for r in src.values() if r["prior"]]
    g = []
    with F.Run("0223 acoustic overlap", ["align"]).stage("align") as stage:
        M, WAVES = refs(src, targets)
        with ProcessPoolExecutor(7) as pool:
            for i, h in enumerate(pool.map(search, jobs, chunksize=2), 1):
                g.extend(h)
                if i % 30 == 0 or i == len(jobs):
                    stage.update(i, len(jobs))
    save(OUT / "align.json", g)
    selfmatch = [r for r in g if r["a"] == r["b"] and r["wave"] > 0.99]
    print(
        len(jobs),
        len(selfmatch),
        "self matches",
        len(g),
        "checked",
        sum(z["linked"] for z in g),
    )
    assert len(selfmatch) == len(IDS)


if __name__ == "__main__":
    main()
