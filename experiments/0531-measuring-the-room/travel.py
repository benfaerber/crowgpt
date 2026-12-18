import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

from itertools import combinations

import soundfile as sf
from scipy import fft

MICS = np.array(
    [
        [682.0, -1060.0, 775.0],
        [303.0, -1266.0, 775.0],
        [682.0, -1434.0, 775.0],
        [1020.0, -1266.0, 775.0],
        [855.0, -1266.0, 1265.0],
    ]
)
PI, PJ = np.array(list(combinations(range(5), 2))).T
SR = 24414.0
SCALE = SR / 343000.0
LAG = 128
OUT = co.ROOT.parent.parent / "experiments" / HERE.name


def subset(which="first"):
    rows, b = co.tables()
    first = co.sample(rows, 256)
    if which == "first":
        return first, co.index(rows, b)
    ids = {r["id"] for r in first}
    assert which == "remaining"
    return [r for r in co.sample(rows) if r["id"] not in ids], co.index(rows, b)


def positions(rows):
    ids = {r["id"] for r in rows}
    q = {
        r["id"]: co.unpack(r["keypoints_3d"])
        for r in co.records("main", ["id", "keypoints_3d"])
        if r["id"] in ids
    }
    pos = np.zeros((len(rows), 4, 5, 3))
    use = np.zeros((len(rows), 4), bool)
    for i, r in enumerate(rows):
        x = q[r["id"]]
        pos[i, : x.shape[1]] = x[len(x) // 2]
        use[i, : x.shape[1]] = True
    return pos, use


def load_audio(r):
    path = co.ROOT / r["audio_path"]
    assert path.is_file()
    x, hz = sf.read(path)
    assert hz == SR and x.shape[1] == 5 and np.isfinite(x).all() and np.all(x.std(0) > 0)
    return x


def delays(p, mics=MICS, scale=SCALE):
    d = np.linalg.norm(p[..., None, :] - mics, axis=-1) * scale
    return d[..., PI] - d[..., PJ]


def space(x, bands=None):
    if bands is None:
        bands = {
            "all": (0, SR / 2, 1.0),
            "voice": (500, 5000, 1.0),
            "upper": (3000, 10000, 1.0),
            "wide": (500, 10000, 1.0),
            "partial": (500, 10000, 0.7),
            "raw": (500, 5000, 0.0),
        }
    z = x - x.mean(0)
    n = fft.next_fast_len(len(x) + 2 * LAG, real=True)
    v = fft.rfft(z.T, n=n)
    freq = fft.rfftfreq(n, 1 / SR)
    cross = v[PI] * v[PJ].conj()
    mag = np.abs(cross)
    out = {}
    for key, (lo, hi, alpha) in bands.items():
        mask = (freq > lo) & (freq <= hi)
        y = cross / np.maximum(1.0e-16, mag) ** alpha * mask[None, :]
        den = np.maximum(1.0e-15, np.abs(y).sum(1, keepdims=True))
        c = fft.irfft(y / den, n=n) * n / 2
        out[key] = np.concatenate((c[:, -LAG:], c[:, : LAG + 1]), axis=1)
    return out


def prepare(rows, marks, stage, bands=None):
    pos, valid = positions(rows)
    gt = np.array([r["vocalizer_idx"] for r in rows])
    c = np.array([r["experiment"] for r in rows])
    buf = {}
    level = []
    for i, r in enumerate(rows):
        x = load_audio(r)
        level.append(np.std(x, axis=0))
        for k, y in space(x, bands).items():
            buf.setdefault(k, []).append(y)
        if (i + 1) % 64 == 0 or i + 1 == len(rows):
            stage.update(i + 1, len(rows))
    shared = np.array([co.maximum(q, marks) for q in rows])
    return {
        "poses": pos,
        "valid": valid,
        "labels": gt,
        "groups": c,
        "shared": shared,
        "levels": np.array(level),
        "event": np.array([r["id"] for r in rows]),
        **{k: np.array(t) for k, t in buf.items()},
    }


def lookup(cc, expected, half=0):
    # event × component × lag, event × candidate × component
    x = np.clip(expected + LAG, half, 2 * LAG - half)

    def at(i):
        return np.take_along_axis(cc[:, None, :, :], i[:, :, :, None], axis=-1)[..., 0]

    if half:
        q = np.rint(x).astype(int)
        return np.maximum.reduce([at(q + delta) for delta in range(-half, half + 1)])
    k = np.floor(x).astype(int)
    return at(k) * (k + 1 - x) + at(np.minimum(2 * LAG, k + 1)) * (x - k)


def wins(z, p):
    scores = np.where(z["valid"], p, -np.inf)
    win = scores == scores.max(1, keepdims=True)
    return win[np.arange(len(win)), z["labels"]] / win.sum(1)


def summaries(z, p):
    hit = wins(z, p)
    labels = z["labels"]
    g = z["groups"]
    n = len(hit)
    q = z["poses"][:, :, 0]
    spacing = np.linalg.norm(q - q[np.arange(n), labels, None], axis=2)
    spacing[(~z["valid"]) | (np.arange(4) == labels[:, None])] = np.inf
    dist = spacing.min(1)

    def group(ok):
        return {
            "n": int(ok.sum()),
            "hits": float(hit[ok].sum()),
            "accuracy": float(hit[ok].mean()) if ok.any() else None,
        }

    cohorts = []
    for k in np.unique(g):
        active = g == k
        cohorts.append(
            {
                "all": group(active),
                "birds": [group(active & (labels == h)) for h in range(4)],
                "clear": group(active & (z["shared"] < -0.01)),
                "shared": group(active & (z["shared"] >= 0.02)),
            }
        )
    return {
        "all": group(np.ones(n, bool)),
        "groups": cohorts,
        "near": group(dist < 100),
        "far": group(dist >= 100),
    }


def scan(z):
    pos = z["poses"][:, :, 0]
    est = delays(pos)
    n = len(pos)
    true = est[np.arange(n), z["labels"]]
    loud = MICS[z["levels"].argmax(1)]
    result = {"loud": summaries(z, -np.linalg.norm(pos - loud[:, None], axis=2))}
    for key in ["all", "voice", "upper", "wide", "partial", "raw"]:
        v = z[key]
        exact = lookup(v, est)
        for name, p in [
            (key, exact.mean(2)),
            (key + "_walls", exact[:, :, PJ < 4].mean(2)),
            (key + "_opposite", lookup(v, -est).mean(2)),
            *[(key + "_" + str(h), lookup(v, est, h).mean(2)) for h in [2, 5, 20]],
        ]:
            result[name] = summaries(z, p)
    audit = []
    for group in np.unique(z["groups"]):
        mask = z["groups"] == group
        cc = z["wide"][mask]
        peak = np.argmax(cc[:, :, LAG - 60 : LAG + 61], axis=2) - 60
        err = peak - true[mask]
        delta = np.arange(-25, 26)
        d = lookup(cc, true[mask, None, :] + delta[:, None]).mean(0)
        audit.append(
            {
                "n": int(mask.sum()),
                "offset": delta[d.argmax(0)].tolist(),
                "max_mean": d.max(0).tolist(),
                "expected": d[25].tolist(),
                "within_3": (abs(err) <= 3).mean(0).tolist(),
                "median_abs_error": np.median(abs(err), axis=0).tolist(),
            }
        )
    return {"scores": result, "audit": audit}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    job = Run("0531 Measuring the room", ["spectra", "test"])
    with job.stage("spectra") as st:
        z = prepare(*subset(), st)
        np.savez(OUT / "development.npz", **z)
    with job.stage("test"):
        report = scan(z)
        (HERE / "results.json").write_text(json.dumps(report, allow_nan=False, indent=1) + "\n")
    return report
