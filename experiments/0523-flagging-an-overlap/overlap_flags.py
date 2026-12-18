import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0522-microphones-only"))
import spatial as sp  # isort: skip
import numpy as np

rm = sp.rm
sr = sp.tm.SR
bp = rm.ag.bp
Run = rm.Run

import csv

import soundfile as sf


def threshold():
    s = json.loads((sp.HERE / "results.json").read_text())
    r = s["sessions"][2]["512"]["all"]["residual"]
    return (r["single"] + r["double"]) / 2


def short_tags(name):
    with (bp.ROOT / "calls.csv").open() as f:
        z = list(csv.DictReader(f))
    pairs = [[] for _ in range(8)]
    for r in z:
        if r["clustername"] not in ["unpair", "consolidated", "clean"]:
            continue
        if r["individual"] not in ("bird1", "bird2"):
            continue
        g = int(r["individual"][-1]) - 1
        if name == "radio" and int(r["channelIndex"]) != g:
            continue
        a, b = (float(r[col]) for col in ("onset", "offset"))
        if not np.isfinite(a + b):
            continue
        i = int(a // 15)
        if b > (i + 1) * 15 or i < 0 or i >= 8:
            continue
        pairs[i].append((round((a - i * 15) * sr), round((b - i * 15) * sr), g))
    return pairs


def subset(x, span, fs, center=False):
    a, b = sp.wk.singles_and_doubles(span, 0, len(x))
    data = []
    for lo, hi, g in a + b:
        if hi - lo < 768:
            continue
        start = (lo + hi - 768) // 2
        sound = x[start : start + 768] if center else x[lo:hi]
        m = sp.measures(sound, fs, 512)
        data.append([g == 2, (hi - lo) / fs, m["residual"], m["entropy"], m["rms"]])
    return np.asarray(data).reshape(-1, 5)


def evaluate(data, cut):
    neg = data[data[:, 0] == 0]
    pos = data[data[:, 0] == 1]
    n = len(neg)
    m = len(pos)
    fp = int(np.sum(neg[:, 2] > cut))
    tp = int(np.sum(pos[:, 2] > cut))
    out = {
        "single": n,
        "double": m,
        "true": tp,
        "false": fp,
        "sensitivity": tp / m if m else None,
        "false_rate": fp / n if n else None,
        "precision": tp / (tp + fp) if tp + fp else None,
    }
    if m and n:
        out["auc"] = {
            k: rm.rates((pos[:, i, None] - neg[:, i]).ravel())
            for i, k in enumerate(["length", "residual", "entropy", "level"], 1)
        }
        candidates = list(neg)
        differences = []
        for a in pos:
            if not candidates:
                break
            j = min(range(len(candidates)), key=lambda j: abs(np.log(candidates[j][1] / a[1])))
            differences.append(a - candidates.pop(j))
        out["matched"] = len(differences)
        out["hits"] = [float(round(rm.rates(t) * len(t), 3)) for t in np.array(differences).T[1:]]
    return out


def together(groups, cut):
    indiv = [evaluate(g, cut) for g in groups]
    pos = [r for r in indiv if r["single"] and r["double"]]
    neg = [r for r in indiv if r["single"]]
    all_data = np.concatenate(groups)
    bins = [(0.0, 0.08), (0.08, 0.16), (0.16, 10.0)]
    by_len = [evaluate(all_data[(all_data[:, 1] >= a) & (all_data[:, 1] < b)], cut) for a, b in bins]
    return {
        "sessions": indiv,
        "all": evaluate(all_data, cut),
        "lengths": by_len,
        "true_mean": float(np.mean([v["sensitivity"] for v in pos])) if pos else None,
        "false_mean": float(np.mean([v["false_rate"] for v in neg])),
        "auc_mean": {
            k: float(np.mean([r["auc"][k] for r in pos]))
            for k in ["length", "residual", "entropy", "level"]
        }
        if pos
        else None,
        "matched": sum(v["matched"] for v in pos),
        "hits": np.sum([r["hits"] for r in pos], axis=0).tolist() if pos else None,
    }


def short():
    z, r = sf.read(bp.ROOT / "ZF_pairs.wav")
    assert r == sr
    x = z.reshape(8, 15 * r, 7)[:, :, 2:6]
    return {
        k: [subset(t, p, r, center=k == "center") for t, p in zip(x, short_tags(k), strict=True)]
        for k in ["both", "radio", "center"]
    }


def long_files():
    v = []
    for k in (1, 2):
        with rm.raw(k) as f:
            x = f["daqSignals"][:4].T.astype(float)
            names = list(f["recInfo"].attrs["radioChNames"])
        v.append(subset(x, rm.spans(rm.table(k), names, len(x)), rm.SR))
    return v


def clean():
    pw = sp.tm.pw
    v = []
    for r in pw.selections():
        spans = [(a, b, r["sensor"]) for a, b in r["events"]]
        x = pw.samples(r)[:, 2:6]
        v.append(subset(x, spans, sr))
    return v


def main():
    cut = threshold()
    with Run("0523 Single-clip flags", ["scan"]).stage("scan") as st:
        results = {k: together(x, cut) for k, x in short().items()}
        st.update(1, 3)
        results["continuous"] = together(long_files(), cut)
        st.update(2, 3)
        results["selected"] = together(clean(), cut)
        st.update(3, 3)
    primary = results["both"]
    results["threshold"] = cut
    results["passes"] = primary["true_mean"] >= 0.6 and primary["false_mean"] <= 0.2
    (HERE / "results.json").write_text(json.dumps(results, allow_nan=False, indent=1) + "\n")
    return results
