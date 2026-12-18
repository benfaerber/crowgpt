import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0518-heard-across-the-room"))
import room_match as rm  # isort: skip
import numpy as np

Run = rm.Run

from scipy import signal, stats

SR = rm.SR


def starts(rows, names, size, quiet=0.5):
    all_times = np.array(sorted((int(r["onset"]) - 1, int(r["offset"])) for r in rows))
    tagged = [(a, k) for a, _, k in rm.spans(rows, names, size)]
    guard = round(SR * 0.035)
    out = []
    for t, ch in tagged:
        group = [(a, k) for a, k in tagged if abs(t - a) < guard]
        if len({k for a, k in group}) != 1 or t != min(a for a, k in group):
            continue
        near = all_times[np.abs(all_times[:, 0] - t) < guard, 0]
        start = int(near.min())
        old = all_times[all_times[:, 0] < start]
        last = old[:, 1].max(initial=0)
        if start < 0.6 * SR or start - last < SR * quiet:
            continue
        out.append((start, ch))
    return np.asarray(sorted(set(out)), int).reshape(-1, 2)


def read(k):
    with rm.raw(k) as f:
        names = list(f["recInfo"].attrs["radioChNames"])
        x = f["radioSignals"][:].T.astype(float)
        q = np.stack([f["radioFrameSignals/powR" + a][:].T for a in "ABCD"], axis=2).astype(float)
        assert f["recInfo"].attrs["nSamplesPerFrame"] == 512 and len(x) == len(q) * 512
        assert np.isfinite(q).all() and np.isfinite(x).all()
    return rm.table(k), names, x, q


def band(x, limits):
    sos = signal.butter(4, limits, fs=SR, btype="bandpass", output="sos")
    return signal.sosfilt(sos, x - x[:1], axis=0)


def changes(data, onsets, stop=-0.05, width=0.15, delay=0.25, step=1):
    """RMS differences in log units. Use only complete past frames or samples."""

    def take(end):
        lo = (onsets + np.floor((end - width) * SR).astype(int)) // step
        hi = (onsets + np.floor(end * SR).astype(int)) // step
        assert np.all((lo >= 0) & (hi > lo) & (hi <= len(data)))
        p = np.array([np.mean(data[a:b] ** 2, 0) for a, b in zip(lo, hi, strict=True)])
        return 0.5 * np.log(np.maximum(1e-24, p))

    return take(stop) - take(stop - delay)


def exact(block, who, choice):
    """Condition on labels and categories of decision within each block."""
    prob = np.array([1.0])
    for g in np.unique(block):
        choose = choice[block == g]
        n = len(choose)
        m = int(np.sum(who[block == g] == 0))
        z = int(np.sum(choose == 0))
        t = int(np.sum(choose == 0.5))
        dist = np.zeros(2 * m + 1)
        # Twice the score for assigning class-zero marks to class-zero votes plus half-ties.
        for ties in range(max(0, m - (n - t)), min(t, m) + 1):
            votes = np.arange(m - ties + 1)
            a = stats.hypergeom.pmf(ties, n, t, m)
            b = stats.hypergeom.pmf(votes, n - t, z, m - ties) if n > t else 1.0
            dist[ties + 2 * votes] = dist[ties + 2 * votes] + a * b
        prob = np.convolve(prob, dist)
    assert np.isclose(prob.sum(), 1.0)
    observed = round(2 * np.sum(1 - choice[who == 0]))
    return float(min(1.0, prob[observed:].sum()))


def summary(marks, v):
    t, h = marks.T
    n = len(t)
    diff = v[:, 0] - v[:, 1]
    choice = 0.5 - 0.5 * np.sign(diff)
    correct = 1 - abs(choice - h)
    scores = [float(np.mean(correct[h == i])) for i in (0, 1)]
    gaps = diff * (1 - 2 * h)
    return {
        "n": n,
        "count": np.bincount(h, minlength=2).tolist(),
        "hits": [float(correct[h == i].sum()) for i in (0, 1)],
        "each": scores,
        "balanced": float(np.mean(scores)),
        "p": exact(t // round(SR * 60), h, choice),
        "median_ratio": np.exp(np.median(v[np.arange(n)[:, None], np.c_[h, 1 - h]], axis=0)).tolist(),
        "median_relative": float(np.exp(np.median(gaps))),
    }


def series(k):
    rows, names, x, q = read(k)
    marks = starts(rows, names, len(x))
    stricter = starts(rows, names, len(x), 1.0)
    out = {}
    motion = np.sqrt(np.mean(np.diff(q, axis=0, prepend=q[:1]) ** 2, axis=2))
    out["antennas"] = summary(marks, changes(motion, marks[:, 0], step=512))
    for name, limits in [
        ("main", (12, 23)),
        ("mid", (25, 50)),
        ("slow", (2, 10)),
        ("higher", (80, 300)),
        ("voice", (700, 3200)),
    ]:
        y = band(x, limits)
        out[name] = summary(marks, changes(y, marks[:, 0]))
        if name == "main":
            out["second"] = summary(stricter, changes(y, stricter[:, 0]))
            out["early"] = summary(marks, changes(y, marks[:, 0], stop=-0.1))
            out["later"] = summary(marks, changes(y, marks[:, 0], stop=-0.02))
            out["far"] = summary(stricter, changes(y, stricter[:, 0], stop=-0.55))
    return out


def main():
    out = []
    with Run("0521 Before a marked start", ["compare"]).stage("compare") as st:
        for k in (1, 2):
            out.append(series(k))
            st.update(k, 2)
    payload = {
        "sessions": out,
        "passes": all(s["main"]["balanced"] >= 0.6 and s["main"]["p"] <= 0.05 for s in out),
    }
    (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
