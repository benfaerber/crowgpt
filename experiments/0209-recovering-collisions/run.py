"""Direct event and contributor comparisons after learning the overlap detector."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0208-source-attribution"))
from activity import OUT, save
from summary206 import evaluate


def load(half):
    sets = [
        ("0206-hidden-callers", "controls"),
        ("0207-matched-pace", "recovery"),
        (OUT.name, "own"),
        (OUT.name, "outside"),
    ]
    a, b, c, d = [
        {
            r["id"]: r
            for r in json.loads((OUT.parent / f / f"{p}{half}.json").read_text())
        }
        for f, p in sets
    ]
    out = []
    for key, r in d.items():
        clips = []
        for w, x, y, z in zip(*[h[key]["trials"] for h in [a, b, c, d]], strict=True):
            assert w["truth"] == x["truth"] == y["truth"] == z["truth"]
            clips.append(
                {k: w[k] for k in ["truth", "central", "phase", "blind", "exemplar"]}
                | {"loose": x["loose"], "own": y["main"], "outside": z["main"]}
            )
        out.append(
            {"id": key, "who": r["who"], "trials": clips, "species": r["species"]}
        )
    return out


def errors(r, k):
    for m in r["trials"]:
        for i, times in enumerate(m["truth"]):
            for t in times:
                p = m[k]["pred"][i]
                t0 = min(p, key=lambda x: abs(x - t)) if p else t + 999
                yield min(abs(b - t) for b in m["truth"][1 - i]) <= 10, 10 * (t0 - t)


def detail(data, k):
    z = np.array([e for r in data for e in errors(r, k)])
    out = {}
    for group, select in [
        ("close", z[:, 0] == 1),
        ("apart", z[:, 0] == 0),
        ("all", np.ones(len(z), bool)),
    ]:
        v = z[select, 1]
        g = v[abs(v) <= 100]
        out[group] = {
            "n": len(v),
            "r50": np.mean(abs(v) <= 50),
            "r100": len(g) / len(v),
            "lag_ms": g.mean(),
            "abs_ms": np.mean(abs(g)),
        }
    return out


def summary(g, k):
    t = g["trials"]
    err = np.array(list(errors(g, k)))
    a = np.stack([err[:, 0], 1 - err[:, 0]])
    hits = (abs(err[:, 1]) <= 100).astype("f")
    p = [m[k] for m in t]
    den = a.sum(1)
    rec = (a @ hits) / np.maximum(1, den)
    rec[den == 0] = np.nan
    return np.r_[
        hits.mean(),
        rec,
        np.mean([m["exact"] for m in p]),
        np.mean([m["central"] is not None for m in p]),
        sum(m["out"] - m["hit"] for m in p) / len(p),
    ]


def differences(data, ref):
    by = defaultdict(list)
    for r in data:
        by[r["who"]].append(summary(r, "outside") - summary(r, ref))
    vals = np.array(
        [
            np.sum(np.nan_to_num(q), 0) / np.maximum(np.isfinite(q).sum(0), 1)
            for q in by.values()
        ]
    )
    ok = np.array([np.isfinite(q).any(0) for q in by.values()])
    rng = np.random.default_rng(209)
    result = {}
    for i, k in enumerate(["recall", "collision", "apart", "exact", "paired", "extra"]):
        a = vals[ok[:, i], i]
        w = rng.exponential(size=(5000, len(a)))
        result[k] = {
            "contributors": len(a),
            "positive": int(sum(a > 0)),
            "difference": [a.mean(), *np.quantile((w @ a) / w.sum(1), [0.025, 0.975])],
        }
    return result


def main():
    out = {}
    for h in [0, 1]:
        data = load(h)
        keys = ["blind", "exemplar", "loose", "own", "outside"]
        res = evaluate(data, keys)
        print(h, res["files"], res["contributors"], "contributors")
        for k in keys:
            v = res[k]
            v["timing"] = detail(data, k)
            print(
                k,
                np.array(
                    [
                        v["recall"],
                        v["precision"],
                        v["exact"],
                        v["paired"],
                        v["found"],
                        v["timing"]["close"]["r100"],
                        v["timing"]["apart"]["r100"],
                    ]
                ).round(3),
            )
        res["vs"] = {k: differences(data, k) for k in keys[:-1]}
        res["species"] = {
            k: evaluate([r for r in data if r["species"] == k], ["blind", "outside"])
            for k in sorted({r["species"] for r in data})
        }
        out[str(h)] = res
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
