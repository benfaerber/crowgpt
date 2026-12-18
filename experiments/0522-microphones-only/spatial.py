import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0520-hearing-both-voices"))
import weaker as wk  # isort: skip
import numpy as np

tm = wk.tm
rm = tm.rm
Run = rm.Run


def long(k):
    with rm.raw(k) as f:
        names = list(f["recInfo"].attrs["radioChNames"])
        n = f["daqSignals"].shape[1]
        span = rm.spans(rm.table(k), names, n)
        p = round(0.1 * rm.SR)
        singles, doubles = wk.singles_and_doubles(span, p, n)
        out = []
        for a, b, _ in doubles:
            i, j, h = min(singles, key=lambda r: abs(np.log((r[1] - r[0]) / (b - a))))
            singles.remove((i, j, h))
            group = [(u, v) for u, v, _ in span if a <= u < b]
            assert len(group) == 2
            together = min(v for u, v in group) - max(u for u, v in group)
            x, y = [f["daqSignals"][:4, u:v].T.astype(float) for u, v in [(a, b), (i, j)]]
            out.append((x, y, rm.SR, h, 1, together / (b - a)))
    return out


def other():
    rows = tm.marks()
    assert rows == json.loads((tm.OUT / "windows.json").read_text())

    def take(r):
        p = r["pad"]
        return tm.samples(r)[p : p + r["length"], 2:6].copy()

    days = sorted({r["name"][3:13] for r in rows})
    return [
        (take(a), take(b), tm.SR, b["h"], days.index(a["name"][3:13]) + 1, None)
        for a, b in zip(rows[::2], rows[1::2], strict=True)
    ]


def spectra(x, sr, n):
    assert x.ndim == 2 and x.shape[1] == 4
    u = x - x.mean(0)
    z = np.lib.stride_tricks.sliding_window_view(u, n, axis=0)[:: n // 4]
    f = np.fft.rfftfreq(n, 1 / sr)
    return np.fft.rfft(z * np.hanning(n), axis=2)[:, :, (f >= 700) & (f <= 3200)].transpose(2, 0, 1)


def residual(v):
    gram = v.conj().transpose(0, 2, 1) @ v
    values = np.linalg.eigvalsh(gram)
    return float(values[:, :-1].sum() / max(1.0e-25, values.sum()))


def measures(x, sr, n):
    v = spectra(x, sr, n)
    powers = np.sum(abs(v[:, :, 0]) ** 2, axis=1)
    probs = powers / max(1.0e-25, powers.sum())
    return {
        "residual": residual(v),
        "two": residual(v[:, :, :2]),
        "entropy": float(-np.sum(probs * np.log(np.maximum(probs, 1.0e-25)))),
        "rms": float(np.sqrt(np.mean(x[:, 0] ** 2))),
    }


def totals(rows):
    if not rows:
        return {"n": 0}
    a, b, *_ = zip(*rows, strict=True)
    out = {"n": len(a)}
    for k in a[0]:
        x = np.array([r[k] for r in a])
        y = np.array([r[k] for r in b])
        out[k] = {
            "hits": float(round(rm.rates(x - y) * len(x), 3)),
            "double": float(x.mean()),
            "single": float(y.mean()),
        }
    return out


def score(pairs, n=512):
    keep = [
        (measures(x, s, n), measures(y, s, n), h, d, f, len(y) / len(x))
        for x, y, s, h, d, f in pairs
        if min(len(x), len(y)) >= n + 2 * (n // 4)
    ]
    out = {"omitted": len(pairs) - len(keep), "all": totals(keep)}
    if n != 512:
        return out
    out["channel"] = [totals([v for v in keep if v[2] == h]) for h in [0, 1]]
    out["date"] = [totals([v for v in keep if v[3] == d]) for d in sorted({p[4] for p in pairs})]
    out["same_length"] = totals([v for v in keep if v[5] == 1])
    out["close_length"] = totals([v for v in keep if 0.8 <= v[5] <= 1.2])
    if keep and keep[0][4] is not None:
        out["fractions_and_residuals"] = [[v[4], v[0]["residual"], v[1]["residual"]] for v in keep]
        out["long_overlap"] = totals([v for v in keep if v[4] >= 0.25])
        out["short_overlap"] = totals([v for v in keep if v[4] < 0.25])
    return out


def main():
    with Run("0522 Microphones alone", ["compare"]).stage("compare") as st:
        out = []
        for i, k in enumerate((1, 2, 0)):
            pairs = long(k) if k else other()
            out.append({str(n): score(pairs, n) for n in [512, 256, 1024]})
            st.update(i + 1, 3)
    q = [s["512"]["all"] for s in out]
    payload = {
        "sessions": out,
        "passes": all(s["n"] and s["residual"]["hits"] >= 0.75 * s["n"] for s in q),
    }
    (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
