"""Learn spatial templates from one half of a recording and score the other."""

import json
import pickle
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0208-source-attribution"))
from activity import OUT as MODEL
from activity import F, features, probabilities, save, sound, sources, templates
from assess import fit, samples
from catalog import INPUT, MAIN, read
from spatial import separate

OUT = MODEL.parent / HERE.name
__all__ = ["MAIN"]


def train():
    data = samples(0)
    parts = list(GroupKFold(n_splits=4).split(data, groups=[r["who"] for r in data]))
    with F.Run("0211 train without target", ["models"]).stage("models") as stage:
        for i, (t, u) in enumerate(parts):
            m = fit([data[j] for j in t])
            people = {data[j]["who"] for j in u}
            (OUT / f"model{i}.pkl").write_bytes(pickle.dumps((people, m)))
            stage.update(i + 1, len(parts))


def models():
    group = [pickle.loads((OUT / f"model{i}.pkl").read_bytes()) for i in range(4)]
    return {k: m for people, m in group for k in people}, pickle.loads(
        (MODEL / "train.pkl").read_bytes()
    )


def peaks(p, x, cut):
    a, b = np.where(np.diff(np.r_[0, p > cut, 0]))[0].reshape(-1, 2).T
    if not len(a):
        return []
    split = a[1:] - b[:-1] >= 8
    ans = []
    for i, j in zip(a[np.r_[True, split]], b[np.r_[split, True]]):
        if not 10 <= j - i <= 78:
            continue
        peak = int(i + np.argmax(x[i:j, 0]))
        ans.append(
            [
                int(i),
                int(j),
                peak,
                round(float(x[peak, 0]), 2),
                round(float(p[i:j].max()), 3),
            ]
        )
    return ans


def analyze(r):
    y = sound(r)
    m = len(y) // 320
    model = MODELS[0].get(r["who"], MODELS[1])
    g = []
    for half in [0, 1]:
        cut = y[: (m - 50) * 160]
        score = y[(m + 50) * 160 :]
        start = m + 50
        if half:
            cut, score, start = score, cut, 0
        ss = separate(cut)
        if not ss:
            continue
        t = len(cut) // 160
        refs = sources(
            {"streams": ss}, [(t + 100, t + 101)] if not half else [(-101, -100)]
        )
        if not refs:
            continue
        proto = templates(cut, refs)
        x = features(score, proto)
        p = probabilities(model, x)
        obs = {
            str(thr): [peaks(v, xt, thr) for v, xt in zip(p, x)]
            for thr in [0.25, 0.5, 0.75]
        }
        meta = {k: r[k] for k in ["id", "half", "species", "who", "det"]}
        g.append(
            meta
            | {
                "test": 1 - half,
                "start": start,
                "end": len(score) // 160,
                "refs": refs,
                "events": obs,
            }
        )
    return g


def process(path):
    r = read(path)
    if r["id"] in SKIP:
        return "excluded"
    try:
        if sf.info(r["path"]).channels != 2:
            return "mono"
        return analyze(r) or "no_reference"
    except (RuntimeError, OSError) as exc:
        return type(exc).__name__


def main():
    global SKIP, MODELS
    OUT.mkdir(parents=True, exist_ok=True)
    if not (OUT / "model3.pkl").exists() or "--retrain" in sys.argv:
        train()
    MODELS = models()
    key = json.loads((OUT.parent / "0201-independent-overlaps/key.json").read_text())
    SKIP = {r["id"] for r in key.values()} | {r.get("other") for r in key.values()}
    files = sorted(INPUT.glob("[0-9]*.pkl"))
    totals = Counter()
    data = []
    with (
        F.Run("0211 spatial templates", ["scan"]).stage("scan") as stage,
        ProcessPoolExecutor(7) as pool,
    ):
        for i, x in enumerate(pool.map(process, files, chunksize=6), 1):
            if isinstance(x, str):
                totals[x] += 1
            else:
                totals["eligible"] += 1
                data.extend(x)
            if i % 80 == 0 or i == len(files):
                stage.update(i, len(files), extra=f"{len(data)} test halves")
    (OUT / "scan.json").write_text(json.dumps(data))
    print(totals, len(data))
    save(HERE / "counts.json", dict(totals))


if __name__ == "__main__":
    main()
