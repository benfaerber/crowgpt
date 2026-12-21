"""Find recurring stereo signatures and mask their time-frequency bins."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0150-when-does-the-partner-enter"))
from display import F, spec, stereo
from endings import records

OUT = F.DATA / "experiments" / HERE.name


def db(p):
    return 10 * np.log10(np.maximum(p, 1e-14))


def signature(y):
    # A unit vector gives the relative gain and phase at each bin.
    z = spec(y)[:, :, 6:134]
    l, r = z[:, 0], z[:, 1]
    cross = l * r.conj()
    a, b = abs(l) ** 2, abs(r) ** 2
    w = a + b
    vec = np.stack([a - b, 2 * cross.real, 2 * cross.imag], axis=-1)
    return w.reshape(-1, 8, 16), vec.reshape(-1, 8, 16, 3)


def anchors(w, v):
    band = w.sum(axis=-1)
    total = band.sum(1)
    loud = db(uniform_filter1d(total, 10))
    lo, hi = np.percentile(loud, [15, 99.5])
    # Select local maxima without imposing an alternating order.
    peaks = find_peaks(loud, distance=21, prominence=4, height=max(lo + 10, hi - 19))[0]
    if len(peaks) < 4:
        return
    peaks = np.sort(peaks[np.argsort(loud[peaks])[-160:]])
    val = uniform_filter1d(v.sum(axis=2), 12, axis=0)[peaks]
    bw = uniform_filter1d(band, 12, axis=0)[peaks]
    weight = np.sqrt(bw / (1e-12 + bw.sum(1, keepdims=True)))
    vec = val / (bw[:, :, None] + 1e-12)
    strength = np.linalg.norm(vec, axis=-1)
    unit = vec / (strength[:, :, None] + 1e-12)
    coherent = (strength * weight**2).sum(axis=1) > 0.68
    # Weighted distance between normalized vectors on shared bands.
    common = weight @ weight.T
    flat = (unit * weight[:, :, None]).reshape(len(peaks), -1)
    sim = (flat @ flat.T) / (common + 1e-9)
    near = (sim > 0.92) & (common > 0.67) & coherent[None, :] & coherent[:, None]
    support = near.sum(1)
    far = (sim < 0.67) & (common > 0.65) & (support[:, None] >= 2) & (support >= 2)
    if not far.any():
        return
    merit = far * (1 - sim) * np.sqrt(support[:, None] * support)
    i, j = np.unravel_index(merit.argmax(), merit.shape)
    # Pool supporting windows independently for both anchors.
    proto = near[[i, j]].astype("f") @ (
        (vec * weight[:, :, None]).reshape(len(vec), -1)
    )
    proto = proto.reshape(2, 8, 3)
    proto /= np.linalg.norm(proto, axis=-1, keepdims=True) + 1e-9
    return proto, peaks[near[i]], peaks[near[j]], lo, hi


def separate(y):
    w, v = signature(y)
    pair = anchors(w, v)
    if pair is None:
        return
    proto, first, second, _lo, hi = pair
    delta = proto[0] - proto[1]
    # Project onto the phase and level contrast. Discard ambiguous bins.
    score = np.einsum("tfkx,fx->tfk", v, delta) / (w + 1e-12)
    norm = np.maximum(0.5 * (delta**2).sum(1), 0.28)
    ratio = score / norm[None, :, None]
    streams = []
    for sign, own, other in [(1, first, second), (-1, second, first)]:
        energy = (w * np.clip((ratio * sign - 0.28) / 0.62, 0, 1)).sum(axis=(1, 2))
        env = db(uniform_filter1d(energy, 5))
        mix = db(uniform_filter1d(w.sum((1, 2)), 5))
        kept = env[own] - mix[own]
        leakage = env[other] - mix[other]
        if np.median(kept) < -4 or np.median(leakage) > -10:
            return
        # Local peaks need enough contrast against both the background and
        # what would leak from the opposing source.
        level = np.median(env[own])
        thr = max(np.percentile(env, 15) + 9, level - 13, hi - 24)
        active = (env > thr) & (env > mix - 7)
        on, off = np.where(np.diff(np.r_[0, active, 0]))[0].reshape(-1, 2).T
        if not len(on):
            return
        separate = on[1:] - off[:-1] >= 8
        on, off = on[np.r_[True, separate]], off[np.r_[separate, True]]
        spans = []
        for a, b in zip(on, off):
            if b - a < 9:
                continue
            peak = a + np.argmax(env[a:b])
            center = env[a:b] > env[peak] - 6
            pure = np.median((env[a:b] - mix[a:b])[center])
            spans.append(
                (
                    int(a),
                    int(b),
                    int(peak),
                    round(float(env[peak] - hi), 2),
                    round(float(pure), 2),
                )
            )
        streams.append(
            {"spans": spans, "anchors": own.tolist(), "leak": float(np.median(leakage))}
        )
    return streams


def scan(r):
    import soundfile as sf

    if len(r["x"]) < 5:
        return "short"
    if sf.info(r["path"]).channels != 2:
        return "mono"
    streams = separate(stereo(r))
    if not streams:
        return "indistinct"
    return {k: r[k] for k in ["id", "who", "half", "det"]} | {"streams": streams}


def main(half):
    import json
    from collections import Counter
    from concurrent.futures import ProcessPoolExecutor

    OUT.mkdir(parents=True, exist_ok=True)
    status = Counter()
    rows = []
    run = F.Run(f"0151 stereo {half}", ["separate"])
    with run.stage("separate") as stage, ProcessPoolExecutor(10) as pool:
        data = list(records(half))
        for i, item in enumerate(pool.map(scan, data, chunksize=4), 1):
            if isinstance(item, str):
                status[item] += 1
            else:
                rows.append(item)
            if i % 100 == 0 or i == len(data):
                stage.update(i, len(data), extra=f"{len(rows)} separated")
    print(status, len(rows))
    (OUT / f"split{half}.json").write_text(json.dumps({"status": status, "rows": rows}))


if __name__ == "__main__":
    main(int(sys.argv[1]))
