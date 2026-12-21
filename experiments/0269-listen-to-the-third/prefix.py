"""Locate a prefix without a lookup of the remaining sequence or sound."""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0268-recover-wild-audio"))
from link import ARCHIVE, DATA, annotations, by, link
from link import OUT as PRIOR

OUT = DATA / "experiments" / HERE.name
HZ = 200
LIMIT = 24
SEARCH = HZ


def prefix_rows():
    """One conditional question per excerpt. Erase the answers at source."""
    for events in by(annotations(), "file").values():
        v = sorted(events, key=lambda r: r["ms"])
        if len(v) < 3 or v[0]["seq"] != v[2]["seq"]:
            continue
        assert [r["position"] for r in v[:3]] == [1, 2, 3]
        for i, r in enumerate(v[:3]):
            yield {
                "file": r["file"],
                "bird": r["bird"],
                "ms": r["ms"],
                "dur": r["dur"] if i < 2 else 0.0,
            }


def candidates():
    cat = json.loads((PRIOR / "catalog.json").read_text())
    files = link(list(prefix_rows()), cat)
    return [r for r in files if len(r["candidates"]) == 1]


def samples(t, sr):
    return np.rint(np.asarray(t) * sr / HZ).astype(int)


def read_native(ref):
    a, rate = sf.read(ARCHIVE / (ref + ".mp3"), dtype="float32", always_2d=True)
    return a.mean(axis=1), rate


def contour(audio, sr):
    # A causal filter followed by 20 ms windows, with a fixed power floor.
    sos = butter(5, [400, 5000], fs=sr, btype="bandpass", output="sos")
    y = sosfilt(sos, audio)
    c = np.r_[0.0, np.cumsum(y * y)]
    t = np.arange(int(len(y) / sr * HZ) + 1)
    lo = np.maximum(samples(t - 2, sr), 0)
    hi = np.minimum(samples(t + 2, sr), len(y))
    return 10 * np.log10(np.maximum((c[hi] - c[lo]) / (hi - lo), 0) + 1e-12)


def clock(f):
    a, b, c = f["events"]
    assert c["dur"] == 0.0
    return np.rint(
        np.array([a["t"], a["t"] + a["dur"], b["t"], b["t"] + b["dur"], c["t"]]) * HZ
    ).astype(int)


def locate(edges, db):
    # For a given shift the farthest observed frame is third onset
    # plus 95 ms. Two more steps certify a local maximum. With the
    # 10 ms half-window this uses at most 115 ms past that onset.
    lags = np.arange(-SEARCH, SEARCH + 1)
    t = lags[:, None] + edges
    ok = (t[:, 0] >= 19) & (t[:, -1] + 21 < len(db))
    u = t[ok]
    if not len(u):
        return None
    c = np.r_[0.0, np.cumsum(db)]
    d = (c[u + 20] - c[u + 3] - c[u - 2] + c[u - 19]) / 17
    d[:, 1::2] *= -1
    measure = d.mean(axis=1)
    x = np.pad(measure, 2, constant_values=-np.inf)
    peak = measure == np.lib.stride_tricks.sliding_window_view(x, 5).max(axis=1)
    hit = (
        peak
        & (measure >= 8)
        & (d[:, ::2].min(axis=1) >= 4)
        & (d[:, 1::2].mean(axis=1) >= 3)
    )
    if not hit.any():
        return None
    i = hit.argmax()
    return int(lags[ok][i]), float(measure[i])


def timing(f):
    a, b, c = f["events"]
    u = b["t"] - a["t"]
    v = c["t"] - b["t"]
    p = (u + v) / 2
    return np.array(
        [p, (p - 0.8) ** 2, v - u, (b["dur"] + a["dur"]) / 2, b["dur"] - a["dur"]]
    )
