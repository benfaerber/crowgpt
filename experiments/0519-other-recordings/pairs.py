import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0518-heard-across-the-room"))
import room_match as rm  # isort: skip
import numpy as np

Run = rm.Run

import pick_windows as pw


def measure(r):
    k = r["sensor"]
    x = pw.samples(r)
    y = rm.ag.band(x[:, :6], sr=pw.SR)
    span = [(a, b, k) for a, b in r["events"]]
    assert len(span) == r["count"] > 0 and all(0 < a < b < len(y) for a, b, _ in span)
    c, _w, p = rm.scores(y, span, sr=pw.SR)
    s = rm.scores(y, span, sr=pw.SR, offset=1)[0]
    return c[:, 0] - c[:, 1], s[:, 0] - s[:, 1], p[:, 0] - p[:, 1]


def per_bird(data):
    m, s, p = data
    out = rm.assess(m)
    shift = rm.assess(s)
    out["raw"] = rm.rates(p)
    out["shift"] = shift["all"]
    out["shift_kept"] = shift["n_kept"]
    out["shift_hits"] = shift["good"]
    out["selective"] = out["accuracy"] if out["accuracy"] is not None else 0.5
    return out


def summary(birds):
    x = birds
    assert len(x) % 2 == 0
    pairs = [float((a["selective"] + b["selective"]) / 2) for a, b in zip(x[::2], x[1::2], strict=True)]
    av = {k: float(np.mean([r[k] for r in x])) for k in ["selective", "coverage", "all", "raw", "shift"]}
    counts = {
        k: sum(r[k] for r in x) for k in ["n", "n_kept", "good", "wrong", "shift_kept", "shift_hits"]
    }
    high = sum(p > 0.8 for p in pairs)
    return {**counts, **av, "pair_accuracy": pairs, "above_80": high}


def main():
    rows = pw.selections()
    assert rows == json.loads((pw.OUT / "windows.json").read_text())
    assert [(r["pair"], r["sensor"]) for r in rows] == [(k, h) for k in range(1, 11) for h in (0, 1)]
    birds = []
    equal = []
    with Run("0519 Equal weight for two singers", ["score"]).stage("score") as st:
        for i, r in enumerate(rows):
            data = measure(r)
            n = min(r["count"], rows[i ^ 1]["count"])
            birds.append(per_bird(data))
            equal.append(per_bird([v[:n] for v in data]))
            st.update(i + 1, len(rows))
    s = summary(birds)
    out = {
        "birds": birds,
        "main": s,
        "equal_events": summary(equal),
        "passes": s["selective"] >= 0.9 and s["coverage"] >= 0.5 and s["above_80"] >= 8,
    }
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
