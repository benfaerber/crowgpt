"""Set a false-alarm threshold on solo recordings before looking for an entry."""

import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0188-solo-or-duet"))
from duet import F, both, candidates, extra_solos, pair, save, series, train_gate
from timing import ROWS, marked


def tracks(row, model):
    y = F.load(row)
    env = F.detect(F.power(y))[0]
    v = [s for s in candidates(env) if s[1] - s[0] >= 9]
    if len(v) < 2:
        return {}
    x = np.array(both(y, [[s] for s in v]))
    level = np.array([env[a:b].max() for a, b in v])
    t = np.array([a for a, b in v])
    out = {}
    for key, keep in [
        ("gate", model.predict(x).astype(bool)),
        ("local", np.ones(len(x), bool)),
    ]:
        if keep.sum() < 2:
            continue
        out[key] = {
            "t": t[keep][1:],
            "voice": np.linalg.norm(np.diff(x[keep], axis=0), axis=1),
            "level": abs(np.diff(level[keep])),
        }
    return out


def metrics(tr, so, val, method, key):
    def maximum(x):
        return max(x[method][key]) if method in x else 0.0

    a = [maximum(x) for x in tr if method in x]
    b = np.array([maximum(x) for x in so])
    c = np.array([maximum(x) for r, x in val])
    out = {
        "calibration": len(a),
        "solo_scored": int((b > 0).sum()),
        "marked_scored": int((c > 0).sum()),
        "auc": roc_auc_score([0] * len(b) + [1] * len(c), np.r_[b, c]),
    }
    for q in [0.8, 0.9, 0.95]:
        cut = np.quantile(a, q)

        def near(r, x, cut=cut):
            if method not in x:
                return False
            m = x[method]
            alarms = m["t"][m[key] > cut]
            return bool(len(alarms) and abs(alarms[0] - r["b"]) <= 15)

        out[str(q)] = {
            "cut": cut,
            "false": int((b > cut).sum()),
            "alarm": int((c > cut).sum()),
            "near": sum(near(r, x) for r, x in val),
            "pair": sum(near(r, x) for r, x in val if r["group"] == "pair"),
        }
    return out


def main():
    first, extra, feat = series()
    rows = list(marked())
    solo = pair(extra)
    days = {r["date"] for r in rows + solo}
    train = [r for r in pair(first) if r["date"] not in days]
    model = train_gate(train, feat)
    src = {r["id"]: r for r in list(F.solo()) + list(extra_solos())}
    tr = [tracks(src[r["id"]], model) for r in train]
    so = [tracks(src[r["id"]], model) for r in solo]
    val = [(r, tracks(ROWS[r["rid"]], model)) for r in rows if "b" in r]
    out = {"train": len(tr), "solos": len(so), "marked": len(val)}
    for method in ["gate", "local"]:
        for key in ["voice", "level"]:
            m = metrics(tr, so, val, method, key)
            out[method + "_" + key] = m
            print(method, key, m)
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
