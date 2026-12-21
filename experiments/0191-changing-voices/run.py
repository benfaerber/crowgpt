"""Paired comparisons of within-turn and between-turn changes."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0183-hard-exchanges"))
from exchange import ROWS, F, marked, save
from identity import original
from voice import patches

KEYS = ["spectrum", "level", "old", "lags"]


def adjacent(src, t):
    y = F.load(src)
    p = F.power(y)
    env = F.detect(p)[0]
    v = []
    for a in t:
        b = min(a + 25, len(env))
        assert b - a >= 9
        top = a + np.argmax(np.convolve(p[a:b].sum(1), np.ones(9), "valid"))
        v.append(
            patches(y, [(a, b)])
            | {"level": [env[a:b].max()], "old": F.voice(p[top : top + 9])}
        )
    return np.stack(
        [np.linalg.norm(np.diff([z[k] for z in v], axis=0), axis=1) for k in KEYS],
        axis=1,
    )


def summary(data, earlier=False):
    q = [r for r in data if len(r["delta"]) >= 2 + int(earlier)]
    if not q:
        return {}
    d = np.stack([r["delta"][-3:-1] if earlier else r["delta"][-2:] for r in q])
    u, idx = np.unique([r["date"] for r in q], return_inverse=True)
    w = np.random.default_rng(191).exponential(size=(5000, len(u)))[:, idx]
    win = 0.5 + 0.5 * np.sign(d[:, 1] - d[:, 0])
    ci = np.quantile((w @ win) / w.sum(1, keepdims=True), [0.025, 0.975], 0)
    return {
        "n": len(d),
        "dates": len(u),
        "scores": {
            k: {
                "wins": win[:, j].sum(),
                "rate": [win[:, j].mean(), *ci[:, j]],
                "medians": np.median(d[:, :, j], 0).tolist(),
            }
            for j, k in enumerate(KEYS)
        },
    }


def main():
    data = []
    for r in marked():
        if "b" not in r or r["gap"] <= 6 or len(r["a"]) < 2:
            continue
        starts = r["a"] + [r["b"]]
        if min(np.diff(starts[-3:])) < 25:
            continue
        data.append(r | {"delta": adjacent(ROWS[r["rid"]], starts)})
    out = {"all": summary(data), "earlier": summary(data, True)}
    for tag in ("pair", "additional"):
        out[tag] = summary([r for r in data if r["group"] == tag])
    for cut in [3, 6, 10]:
        out[f"within{cut}"] = summary([r for r in data if r["delta"][-1, 1] <= cut])
    src = {r["id"]: r for r in F.solo()}
    controls = []
    for r in original():
        if "spans" not in r or len(r["spans"]) < 3:
            continue
        t = [a for a, b in r["spans"]]
        ds = adjacent(src[r["id"]], t)
        for j in range(2, len(t)):
            if min(np.diff(t[j - 2 : j + 1])) >= 25 and t[j] - r["spans"][j - 1][1] > 6:
                controls.append(r | {"n": j, "delta": ds[j - 2 : j]})
    out["solo_by_ordinal"] = {
        n: summary([r for r in controls if r["n"] == n])
        for n in sorted({len(r["a"]) for r in data})
    }
    for tag, v in out.items():
        if "scores" in v:
            print(tag, v["n"], v["scores"]["spectrum"], v["scores"]["level"]["wins"])
    matched = [
        out["solo_by_ordinal"][len(r["a"])]
        for r in data
        if out["solo_by_ordinal"][len(r["a"])]
    ]
    out["solo_weighted"] = {
        k: np.mean([m["scores"][k]["rate"][0] for m in matched]) for k in KEYS
    }
    print("solo", out["solo_weighted"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
