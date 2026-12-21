"""Predict sound type in and out of the candidate window with a fixed head."""

import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from matches import OUT, F, audio, catalog, graded, index, save

# isort: split
import rattle
from paired import qualified

RATE = 48000
WIDTH = 3 * RATE


def start(t, n):
    return max(0, min(n - WIDTH, 48 * (t["first"] + t["last"]) - WIDTH // 2))


def predict(job):
    row, src, trains = job
    y = audio(src, rate_out=RATE)
    i = start(row["train"], len(y))
    if len(y) < WIDTH:
        y = np.pad(y, (0, WIDTH - len(y)))
    grid = range(0, len(y) - WIDTH + 1, WIDTH // 2)
    excluded = [
        (96 * t["first"] - 7200, 96 * t["last"] + 7200) for t in trains if qualified(t)
    ]
    off = [
        a
        for a in grid
        if (a >= i + WIDTH or a + WIDTH <= i)
        and all(a + WIDTH <= s or a >= e for s, e in excluded)
    ]
    on = y[i : i + WIDTH]
    nearest = min(off, key=lambda j: abs(j - i)) if off else None
    sequence = [on] + [y[j : j + WIDTH] for j in off]
    x = np.stack(
        [rattle.ANALYZER._return_embeddings(a[None, :])[0].copy() for a in sequence]
    )
    z = MODEL.decision_function(x)
    g = {"id": row["id"], "score": z[0], "off": len(off)}
    if off:
        g.update(
            nearest=z[1 + off.index(nearest)], best=max(z[1:]), average=np.mean(z[1:])
        )
    return g


def prepare():
    global MODEL
    rattle.init()
    MODEL = pickle.loads((rattle.OUT / "model.pkl").read_bytes())


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    src = {r["id"]: r for r in catalog()}
    features = {r["id"]: r["trains"] for r in index()}
    jobs = [
        (r, src[r["id"]], features[r["id"]]) for r in graded() if r["kind"] != "control"
    ]
    rows = []
    with (
        F.Run("0223 frozen classifier", ["predict"]).stage("predict") as stage,
        ProcessPoolExecutor(5, initializer=prepare) as pool,
    ):
        for i, r in enumerate(pool.map(predict, jobs), 1):
            rows.append(r)
            stage.update(i, len(jobs))
    save(OUT / "predictions.json", rows)


if __name__ == "__main__":
    main()
