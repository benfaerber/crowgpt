import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0509-a-motion-at-each-call"))
import motion as mo  # isort: skip

import numpy as np
from scipy import signal

RATE = mo.RATE
tc = mo.tc
Run = mo.Run

N = 99999


def groups(pos, unk):
    t = pos[:, 0]
    labels = mo.group_by(t, 20)
    all_starts = np.sort(np.r_[t, unk[:, 0], np.inf])
    gap = all_starts[np.searchsorted(all_starts, t, side="right")] - t
    d = pos[:, 1] - t
    return [np.flatnonzero((labels == k) & (gap >= max(d[labels == k]))) for k in np.unique(labels)]


def weights(d, threshold=0.08):
    """Contribution of a frame to the total contrast at each duration slot."""
    dt = np.arange(0, max(d) + 0.02, 1 / RATE)
    base = np.zeros((len(d), len(dt)))
    later = base.copy()
    n = 0
    for i, j in mo.combinations(np.argsort(d), 2):
        if d[j] - d[i] < threshold - 1e-9:
            continue
        a = (dt >= 0.02 - 1e-9) & (dt < d[i] - 0.02 - 1e-9)
        b = (dt >= d[i] + 0.02 - 1e-9) & (dt < d[j] - 0.02 - 1e-9)
        assert a.any() and b.any()
        base[[i, j]] += np.array([[-1.0], [1.0]]) * a / a.sum()
        later[[i, j]] += np.array([[-1.0], [1.0]]) * b / b.sum()
        n += 1
    if n:
        return np.stack((later - base, later, base)) / n, n
    return None, 0


def contrasts(pos, unk, curves, threshold=0.08):
    rows = []
    for group, ix in enumerate(groups(pos, unk), 1):
        d = pos[ix, 1] - pos[ix, 0]
        w, pairs = weights(d, threshold)
        if pairs == 0:
            continue
        sample = np.rint(pos[ix, 0] * RATE).astype(int)[:, None] + np.arange(w.shape[2])
        traces = np.log(np.maximum(1e-8, curves[:, sample].astype(float)))
        # measure × curve × duration label × motion segment
        scores = np.einsum("mit,cjt->mcij", w, traces)
        assert np.max(abs(scores.sum(2))) < 1.0e-9
        rows.append((group, pairs, scores))
    return rows


def summary(obs, null):
    return {
        "observed": float(obs),
        "ratio": float(np.exp(obs)),
        "tail": int((null >= obs - 1e-10).sum() + 1),
        "draws": len(null) + 1,
        "q": np.quantile(null, [0.025, 0.5, 0.975]).tolist(),
    }


def permute(matrix, draws, cyclic, rng, chunk=4000):
    n = matrix.shape[-1]
    ix = np.arange(n)
    out = np.empty((*matrix.shape[:-2], draws))
    for k in range(0, draws, chunk):
        size = min(chunk, draws - k)
        if cyclic:
            slot = (ix[None, :] + rng.integers(n, size=(size, 1))) % n
        else:
            slot = rng.permuted(np.broadcast_to(ix, (size, n)), axis=1)
        out[..., k : k + size] = matrix[..., ix, slot].sum(-1)
    return out


def test(pos, unk, series, threshold=0.08, draws=N):
    rows = contrasts(pos, unk, np.stack(list(series.values())), threshold)
    m = np.stack([z.trace(axis1=-2, axis2=-1) for _, _, z in rows], -1)
    counts = np.array([n for _, n, _ in rows])
    weight = counts / counts.sum()
    a = np.zeros((*m.shape[:-1], draws))
    b = np.zeros_like(a)
    c = np.zeros_like(a)
    rng = np.random.default_rng(510)
    for k, (_, _, z) in enumerate(rows):
        v = permute(z, draws, False, rng)
        a += v / len(rows)
        b += v * weight[k]
        c += permute(z, draws, True, rng) / len(rows)
    out = {"groups": [i for i, _, _ in rows], "pairs": counts.tolist(), "min": threshold}
    for j, label in enumerate(series):
        scores = {}
        for l, measure in enumerate(("change", "later", "earlier")):
            obs = m[l, j]
            scores[measure] = {
                "group": obs.tolist(),
                "positive": int((obs > 0).sum()),
                "mean": summary(obs.mean(), a[l, j]),
                "all_pairs": summary(obs @ weight, b[l, j]),
                "rotation": summary(obs.mean(), c[l, j]),
            }
        out[label] = scores
    return out


def bands(axes):
    return {
        f"movement_{lo}_{hi}": np.linalg.norm(
            signal.sosfiltfilt(
                signal.butter(2, [lo, hi], btype="bandpass", fs=RATE, output="sos"), axes, axis=0
            ),
            axis=1,
        )
        for lo, hi in ((1, 4), (4, 12), (12, 23))
    }


def report():
    axes, motion, pos, unk, sound = mo.inputs()
    other = bands(axes)
    curves = {
        "magnitude": motion,
        "low": sound["low"],
        "high": sound["high"],
        **other,
        **{f"lag{k}": np.roll(motion, -k) for k in [-2, -1, 1, 2]},
    }
    main = test(pos, unk, curves)
    y = main["magnitude"]["change"]
    onset = {
        b: mo.compute(mo.windows(v[:, None], pos[:, 0]), mo.group_by(pos[:, 0], 20))
        for b, v in other.items()
    }
    out = {
        "n": [len(i) for i in groups(pos, unk)],
        "main": main,
        "passes": y["positive"] >= 5 and y["mean"]["tail"] <= 5000 and y["mean"]["observed"] > 0,
        "onset": onset,
    }
    for cut in (0.06, 0.10, 0.12):
        out[str(cut)] = test(pos, unk, {"magnitude": motion, "high": sound["high"]}, cut)
    return out


def main():
    with Run("0510 How long does motion last", ["compare"]).stage("compare"):
        out = report()
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
        return out
