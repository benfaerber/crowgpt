"""A local, resumable archive of three-second acoustic vectors."""

import hashlib
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0223-distinct-trains"))
from matches import F, audio, catalog, index

# isort: split
import rattle

OUT = F.DATA / "experiments" / HERE.name
PART = 112
SR = rattle.SR
WIDTH = SR * 3


def encode(r):
    x = audio(r, rate_out=SR)
    assert len(x) >= int(SR * 0.29) and np.isfinite(x).all()
    t = list(range(0, len(x) - WIDTH + 1, WIDTH))
    if not t or t[-1] + WIDTH < len(x):
        t.append(max(0, len(x) - WIDTH))
    if len(x) < WIDTH:
        x = np.pad(x, (0, WIDTH - len(x)))
    chunks = np.stack([x[j : j + WIDTH] for j in t])
    energy = 10 * np.log10(np.mean(chunks**2, 1) + 1.0e-12)
    z = np.stack(
        [rattle.ANALYZER._return_embeddings(v[None, :])[0].copy() for v in chunks]
    )
    assert np.isfinite(z).all()
    return {"id": r["id"], "x": z, "start": np.array(t, dtype="i4"), "energy": energy}


def batches():
    src = {r["id"]: r for r in catalog()}
    jobs = [src[r["id"]] | {"sha": r["sha"]} for r in index()]
    for i in range(0, len(jobs), PART):
        job = jobs[i : i + PART]
        key = hashlib.sha256(
            json.dumps([(r["id"], r["sha"]) for r in job]).encode()
        ).hexdigest()[:12]
        yield OUT / f"{i:05d}-{key}.pkl", job


def data():
    for path, jobs in batches():
        block = pickle.loads(path.read_bytes())
        assert [r["id"] for r in block] == [r["id"] for r in jobs]
        yield from block


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    items = list(batches())
    full = sum(len(g) for _, g in items)
    done = sum(len(g) for path, g in items if path.exists())
    if done == full:
        return
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    with (
        F.Run("0229 local acoustic bank", ["embed"]).stage("embed") as stage,
        ProcessPoolExecutor(7, initializer=rattle.init) as pool,
    ):
        stage.update(done, full)
        for path, g in items:
            if path.exists():
                continue
            block = list(pool.map(encode, g, chunksize=1))
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(pickle.dumps(block, protocol=5))
            tmp.replace(path)
            done += len(g)
            stage.update(done, full)
            if done % 1120 == 0 or done == full:
                print(done, full, flush=True)


if __name__ == "__main__":
    main()
