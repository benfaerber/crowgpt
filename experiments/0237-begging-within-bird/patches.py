"""Take one fixed high-energy and one low-energy segment, without ID features."""

import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))
sys.path.insert(0, str(HERE.parent / "0142-begging-or-foraging"))
import begging as B
from marked import DATA, Run, read, rows

OUT = DATA / "experiments" / HERE.name
SR = 48000
HOP = SR // 20
LENGTH = 9 * HOP
PASS = butter(4, [500, 4500], btype="bandpass", fs=SR, output="sos")


def represent(wave):
    assert len(wave) == LENGTH
    z = wave.copy()
    edge = np.linspace(0, 1, 480)
    z[:480] *= edge
    z[-480:] *= edge[::-1]
    z *= 0.03 / (np.sqrt(np.mean(z**2)) + 1e-10)
    out = B.embed(np.tile(np.pad(z, (13200, 13200)), 3))
    assert np.isfinite(out).all()
    return out


def positions(x):
    sig = sosfilt(PASS, x)
    e = np.mean(sig[: len(sig) // HOP * HOP].reshape(-1, HOP) ** 2, 1)
    db = 10 * np.log10(np.convolve(e, np.ones(9) / 9, "valid") + 1e-14)
    # Use the 0142 edge protection whenever possible. Gracefully relax
    # it in the short edited archive clips instead of dropping single calls.
    pad = min(5, max(0, (len(db) - 5) // 2))
    ix = np.arange(pad, len(db) - pad)
    good = ix[db[ix] > -95]
    if not len(good):
        return
    loud = good[db[good].argmax()]
    quiet = good[np.argsort(db[good])[len(good) // 5]]
    return int(loud), int(quiet), db[loud], db[loud] - db[quiet]


def extract(r):
    x = read(r, SR)
    if len(x) < LENGTH:
        return None
    pos = positions(x)
    if pos is None:
        return None
    loud, quiet, level, contrast = pos
    return {
        "id": r["id"],
        "sha": r["sha"],
        "loud": represent(x[loud * HOP : loud * HOP + LENGTH]),
        "quiet": represent(x[quiet * HOP : quiet * HOP + LENGTH]),
        "pos": loud,
        "low": quiet,
        "separate": abs(loud - quiet) >= 9,
        "level": level,
        "contrast": contrast,
    }


def data():
    bank = pickle.loads((OUT / "patches.pkl").read_bytes())
    g = rows()
    assert {(r["id"], r["sha"]) for r in g} == set(bank)
    return [
        r | bank[r["id"], r["sha"]] for r in g if bank[r["id"], r["sha"]] is not None
    ]


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g = rows()
    out = {}
    with (
        Run("0237 juvenile vocalizations", ["embeddings"]).stage("embeddings") as stage,
        ProcessPoolExecutor(4, initializer=B.init) as pool,
    ):
        for i, (r, w) in enumerate(
            zip(g, pool.map(extract, g, chunksize=4), strict=True), 1
        ):
            out[r["id"], r["sha"]] = w
            if i % 30 == 0 or i == len(g):
                stage.update(i, len(g))
    (OUT / "patches.pkl").write_bytes(pickle.dumps(out, protocol=5))
    print(len(data()), sum(r["separate"] for r in data()))


if __name__ == "__main__":
    main()
