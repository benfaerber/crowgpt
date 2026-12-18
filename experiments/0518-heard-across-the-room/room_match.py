import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0517-which-channel-agrees"))
import agree as ag  # isort: skip

import csv
import io
import zipfile

import numpy as np

ROOT = ag.bp.ROOT
Run = ag.Run
SR = 24414.0625


def channel_scores(data, a, b, offset=0, radius=0.005, sr=SR):
    """Absolute Pearson scores between two sensors and all available room channels."""
    h = round(sr * radius)
    t = a + round(offset * sr)
    if t + b - a + h > len(data):
        t = a - round(offset * sr)
    assert 0 <= t - h < t + b - a + h <= len(data)
    z = abs(ag.xcorr(data[a:b, :2], data[t - h : t + b - a + h, 2:]))
    return z.max(2), z.argmax(2) - h


def scores(filtered, span, sr=SR, offset=0):
    out = []
    for a, b, k in span:
        c, w = channel_scores(filtered, a, b, offset=offset, sr=sr)
        y = filtered[a:b, :2]
        power = np.mean(y * y, axis=0)
        order = [k, 1 - k]
        out.append((c[order], w[order], power[order]))
    return [np.stack(z) for z in zip(*out, strict=True)]


def rates(m):
    positive = m > 1.0e-10
    negative = m < -1.0e-10
    return float((positive.sum() + 0.5 * (~(positive | negative)).sum()) / len(m)) if len(m) else None


def assess(m):
    """Each margin is correct-channel score minus rival. No decision on split votes."""
    yes = (m > 1.0e-10).all(1)
    no = (m < -1.0e-10).all(1)
    n = len(m)
    use = yes | no
    return {
        "n": n,
        "all": rates(m.mean(1)),
        "votes": [rates(row) for row in m.T],
        "good": int(yes.sum()),
        "wrong": int(no.sum()),
        "n_kept": int(use.sum()),
        "coverage": float(use.mean()) if n else 0.0,
        "accuracy": float(yes[use].mean()) if use.any() else None,
    }


def audit(v, shift, who):
    c, delay, power = v
    m = c[:, 0] - c[:, 1]
    shifted = shift[0][:, 0] - shift[0][:, 1]
    return {
        "primary": assess(m[:, :4]),
        "shift": assess(shifted[:, :4]),
        "raw": rates(power[:, 0] - power[:, 1]),
        "by_channel": [assess(m[who == g, :4]) for g in [0, 1]],
        "all_mics": assess(m),
        "late": np.quantile(delay[:, 0, :4] / SR * 1000, [0.1, 0.5, 0.9]).tolist(),
        "median_r": np.median(c[:, :, :4].mean(2), 0).tolist(),
    }


def table(k):
    with zipfile.ZipFile(ROOT / "annotations.zip") as f:
        paths = sorted(name for name in f.namelist() if name.endswith(".csv"))
        return list(csv.DictReader(io.StringIO(f.read(paths[k - 1]).decode())))


def spans(rows, names, size, combined=False):
    ok = []
    for r in rows:
        if combined and r["segmentType"] == "consolidated" and r["transmitter"] in names:
            name = r["transmitter"]
        elif not combined and r["segmentType"] == "transmitter-based" and r["unsure"] == "0":
            name = r["channel"]
        else:
            continue
        a, b = int(r["onset"]) - 1, int(r["offset"])
        assert 0 <= a < b <= size
        if min(a, size - b) < 0.010 * SR:
            continue
        ok.append((a, b, names.index(name)))
    return sorted(ok)


def overlaps(span):
    a, b, h = np.asarray(span).T
    return ((a[:, None] < b) & (b[:, None] > a) & (h[:, None] != h)).any(1)


def raw(k):
    import h5py

    return h5py.File(ROOT / f"long{k}.h5", "r")


def filtered(k, limits=(700, 3200)):
    with raw(k) as f:
        names = list(f["recInfo"].attrs["radioChNames"])
        assert list(f["recInfo"].attrs["daqChNames"]) == [f"Mic{j}" for j in range(1, 8)]
        assert f["recInfo"].attrs["sampleRate_Hz"] == SR
        x = np.empty((f["radioSignals"].shape[1], 9), order="F")
        for i in range(9):
            p = f["radioSignals"][i] if i < 2 else f["daqSignals"][i - 2]
            x[:, i] = ag.band(p.astype(float), limits, sr=SR)
        assert np.isfinite(x).all()
    return names, x


def session(k):
    names, data = filtered(k)
    rows = table(k)
    counts = {}
    for combined, label in [(False, "transmitter"), (True, "combined")]:
        span = spans(rows, names, len(data), combined)
        active = overlaps(span)
        who = np.array([h for a, b, h in span])
        v = scores(data, span)
        z = scores(data, span, offset=1)
        pieces = {}
        for tag, mask in [("single", ~active), ("overlap", active), ("all", np.ones_like(active))]:
            if not mask.any():
                continue
            pieces[tag] = audit([q[mask] for q in v], [q[mask] for q in z], who[mask])
        counts[label] = pieces
    return counts


def main():
    with Run("0518 Heard across the room", ["measure"]).stage("measure") as st:
        out = []
        for k in (1, 2):
            out.append(session(k))
            st.update(k, 2)
        results = [v["transmitter"]["single"]["primary"] for v in out]
        passes = all(v["coverage"] >= 0.5 and (v["accuracy"] or 0) >= 0.9 for v in results)
        payload = {"sessions": out, "passes": passes}
        (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
