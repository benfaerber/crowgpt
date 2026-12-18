import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0513-two-hundred-examples"))
import repertory as rp  # isort: skip

import numpy as np
import soundfile as sf
from scipy import signal

vib = rp.vib
tc = rp.tc
Run = rp.Run
SR = rp.SR
tb = rp.tb


def band(x, sr=SR):
    return vib.filt(x, sr, 12, 23)


def low(x, sr=SR):
    z = vib.convert(x, sr, 10000)
    y = vib.convert(vib.convert(z, 10000, 2000), 2000, 200)
    return band(y, 200)


def paired(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def magnitude(a):
    return np.sqrt(np.mean(np.asarray(a, dtype=float) ** 2, axis=-1))


def score(x, n, radius=3):
    """Symmetric second difference at 200 ms, n is the estimated onset."""
    y = np.log(np.maximum(1e-11, x))
    smooth = np.convolve(y, np.ones(2 * radius + 1) / (2 * radius + 1), "same")
    return smooth[n + 1] - 0.5 * (smooth[n - 9] + smooth[n + 11])


def alignment(hit):
    f = tc.paths()[0][hit["mic"] - 1]
    j = hit["item"]
    with sf.SoundFile(f) as g:
        sr = g.samplerate
        g.seek(round((hit["start"] - 3) * sr))
        long = g.read(9 * sr)
    a = low(long, sr)[600:1200]
    b = low(rp.wave(j))
    clean = band(rp.wave(j))[::80]
    t, u = rp.interval(j)
    central = (np.arange(600) >= 100) & (np.arange(600) < 500)
    outside = central & ((np.arange(600) < t * 200) | (np.arange(600) > u * 200))
    idx = round(t * 50)
    return {
        "id": j,
        "r": paired(a[central], b[central]),
        "direct": paired(a[central], clean[central]),
        "outside": paired(a[outside], b[outside]),
        "ratios": [float(np.exp(score(tc.rms(v, 200), idx))) for v in (a, b, clean)],
    }


def quantize(x, factor=1.0):
    y = x - np.mean(x)
    z = y * factor / max(abs(y).max(), 1e-12)
    return np.floor(np.clip(z, -1.0, 32767 / 32768) * 32768) / 32768


def versions(x):
    y = signal.sosfiltfilt(signal.butter(8, 120, fs=SR, btype="highpass", output="sos"), x)
    y /= max(1e-14, abs(y).max())
    return {
        "linear": quantize(y),
        "clip": quantize(y, 1.5),
        "quadratic": quantize(y + 0.1 * y * y),
        "square": y * y,
    }


def padded(x):
    return low(np.pad(x, SR, mode="reflect"))[200:-200]


def measurements(x, a):
    """A direct full-rate pass and deliberately distorted versions."""
    v = low(x)
    t = band(x)
    direct = tc.rms(t, SR)
    k = round(50 * a)
    q = slice(k - 2, k + 5)
    clean = slice(100, 500)
    n = slice(4 * (k - 2), 4 * (k + 5))
    amp = magnitude(v[n])
    d = {
        "observed": magnitude(v[n]) * 32768,
        "profile": tc.rms(v, 200),
        "direct": direct,
        "reflected": tc.rms(padded(x), 200),
        "r": paired(t[::80][clean], v[clean]),
        "steps": magnitude(v[clean]) * 32768,
    }
    for kind, vv in versions(x).items():
        waveform = low(vv)
        curve = tc.rms(waveform, 200)
        delta = score(curve, k)
        d[kind + "_on"] = magnitude(curve[q]) / max(1e-12, amp)
        d[kind + "_db"] = delta
        d[kind + "_sync"] = paired(waveform[clean], v[clean])
        d[kind + "_max"] = max(abs(paired(waveform[100 + j : 500 + j], v[clean])) for j in range(-4, 5))
        d[kind + "_above"] = magnitude(curve[q]) * 32768
        if kind == "linear":
            d["padded_leakage"] = magnitude(padded(vv)[n]) / max(1e-12, amp)
    return d


def shuffle_centers(y, t, group, draws=99999):
    """Permute onset marks within deployment with centers fixed."""
    k = np.rint(t * 50).astype(int)
    rng = np.random.default_rng(514)
    score = 0.0
    null = np.zeros(draws)
    groups = np.unique(group)
    change = []
    for unit in groups:
        use = group == unit
        a = y[use][:, k[use]]
        observed = np.diag(a).mean()
        score += observed / len(groups)
        change.append(observed - a.mean())
        n = len(a)
        order = np.arange(n)
        indices = rng.permuted(np.broadcast_to(order, (draws, n)), axis=1)
        null += a[order, indices].mean(1) / len(groups)
    return {
        "score": score,
        "mean": float(null.mean()),
        "diff": float(np.mean(change)),
        "higher": int((np.array(change) > 1e-9).sum()),
        "eligible": int((abs(np.array(change)) > 1e-9).sum()),
        "tail": int((null >= score - 1e-10).sum() + 1),
        "draws": draws + 1,
        "q": np.quantile(null, [0.025, 0.5, 0.975]).tolist(),
    }


def grouped(y, g):
    return np.array([y[g == v].mean(0) for v in np.unique(g)])


def stats(p):
    return np.quantile(p, [0.1, 0.5, 0.9]).tolist()


def omission(score, unit, group):
    v = [grouped(score[unit != v], group[unit != v]).mean() for v in np.unique(unit)]
    return {"count": len(v), "ratio": [float(np.exp(min(v))), float(np.exp(max(v)))]}


def summarize(z, rows, t):
    g = np.array([r["tag"] for r in rows])
    site = np.array([r["site"] for r in rows])
    kind = np.array([r["label"] for r in rows])
    n = np.rint(t[:, 0] * 50).astype(int)
    end = np.rint(t[:, 1] * 50).astype(int)
    idx = np.arange(len(t))
    curves = z["profile"]
    scores = np.stack([tb.burst(a) for a in curves])
    y = scores[idx, n]
    d = z["direct"]
    start = np.array([score(a, b) for a, b in zip(d, n, strict=True)])
    short = np.array([score(a, b, 2) for a, b in zip(curves, n, strict=True)])

    def by(x, sub=None):
        if sub is None:
            sub = np.ones(len(g), bool)
        return float(np.exp(grouped(x[sub], g[sub]).mean()))

    out = {
        "n": len(g),
        "steps": stats(z["steps"]),
        "onset_steps": stats(z["observed"]),
        "direct_r": stats(z["r"]),
        "omit_site": omission(y, site, g),
        "omit_type": omission(y, kind, g),
        "ratios": {
            "full": by(y),
            "direct": by(start),
            "reflected": by(np.array([score(a, b) for a, b in zip(z["reflected"], n, strict=True)])),
            "short": by(short),
            "center": by(scores[:, 75]),
            "end": by(scores[idx, end]),
            "top_nine_tenths": by(y, z["steps"] >= np.quantile(z["steps"], 0.10)),
        },
        "permuted": shuffle_centers(scores, t[:, 0], g),
        "distortion": {},
        "padded_leakage": stats(z["padded_leakage"]),
    }
    for key in ("linear", "clip", "quadratic", "square"):
        name = key + "_"
        out["distortion"][key] = {
            "fraction": stats(z[name + "on"]),
            "ratio": by(z[name + "db"]),
            "steps": stats(z[name + "above"]),
            "r": stats(z[name + "sync"]),
            "abs_peak": stats(z[name + "max"]),
            "many": int((z[name + "on"] > 0.5).sum()),
            "matched": int(((z[name + "on"] > 0.5) & (z[name + "max"] > 0.7)).sum()),
        }
    return out


def main():
    known = json.loads((rp.HERE / "results.json").read_text())["crosswalk"]["matches"]
    rows = rp.labels()
    intervals = np.stack([rp.interval(x["id"]) for x in rows])
    use = np.array([not r["mics"] for r in rows])
    out = {"matches": [alignment(hit) for hit in known]}
    job = Run("0514 Distortion and centering checks", ["audio", "control"])
    with job.stage("audio") as st:
        from concurrent.futures import ThreadPoolExecutor

        def task(i):
            return measurements(rp.wave(i + 1), intervals[i, 0])

        data = []
        with ThreadPoolExecutor(3) as pool:
            for k, output in enumerate(pool.map(task, range(len(rows)))):
                data.append(output)
                st.update(k + 1, len(rows))
    with job.stage("control"):
        z = {k: np.stack([a[k] for a in data]) for k in data[0]}
        out["all"] = summarize(z, rows, intervals)
        out["other"] = summarize(
            {k: v[use] for k, v in z.items()}, [r for r in rows if not r["mics"]], intervals[use]
        )
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
