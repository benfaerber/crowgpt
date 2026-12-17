"""Move loud calls farther away the way the field does it: less treble, less level, same noise.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/audit_far.py
"""

from concurrent.futures import ProcessPoolExecutor

import audit_sound as S
import numpy as np
from audit import CACHE, Recordings

OUT = CACHE / "audit-far.npz"
LOUD, PER_RECORDING = 20.0, 3
STEPS = tuple((metres, drop) for drop in (0, 6, 12) for metres in (0, 50, 100, 200))


class Farther(S.Embedder):
    """Takes treble and level from a call, then lays the recording's own background over it."""

    def bed(self, y, quiet, length):
        a, b = max(quiet, key=lambda q: q[1] - q[0])
        sound = y[int(a * S.SR):int(b * S.SR)].copy()
        n = S.SR // 100
        ramp = np.linspace(0, 1, n)
        sound[:n] = sound[:n] * ramp + sound[-n:] * ramp[::-1]
        return np.resize(sound[:-n], length)

    def moved(self, path, calls, quiet):
        y = self.audio(path)
        out = []
        for metres, drop in STEPS:
            vectors = []
            for on, off in calls:
                cut = y[int(max(0, on - self.EDGE) * S.SR):int((off + self.EDGE) * S.SR)]
                wide = np.pad(cut, S.SR // 10)
                hz = np.fft.rfftfreq(len(wide), 1 / S.SR)
                loss = np.interp(hz, S.HZ, S.DB_PER_KM) * metres / 1000 + drop
                far = np.fft.irfft(np.fft.rfft(wide) * 10 ** (-loss / 20), len(wide))
                far = far[S.SR // 10:S.SR // 10 + len(cut)]
                vectors.append(self.embed(far + self.bed(y, quiet, len(cut))))
            out.append(np.mean(vectors, axis=0))
        return np.array(out)


_worker = None


def start():
    global _worker
    _worker = Farther()


def work(*job):
    return _worker.moved(*job)


def main():
    fresh = Recordings("fresh")
    rows = [i for i, item in enumerate(fresh.items)
            if not fresh.flying[i] and fresh.height[i] >= LOUD and len(item["quiet"])]
    jobs = []
    for i in rows:
        item = fresh.items[i]
        best = np.argsort(-item["height"])[:PER_RECORDING]
        jobs.append((str(S.source(fresh.rows[i])), item["calls"][best], item["quiet"]))
    with ProcessPoolExecutor(3, initializer=start) as pool:
        beds = np.array(list(pool.map(work, *zip(*jobs))))
    np.savez_compressed(OUT, rows=np.array(rows), embeddings=beds)


if __name__ == "__main__":
    main()
