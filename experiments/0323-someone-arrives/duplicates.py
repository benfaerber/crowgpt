"""Clips that are the same recording posted twice, found by their sound.

Two clips match when the crow-band loudness of one, at ten steps a second,
lines up with the other's at some offset. Uploaders joined by a shared clip
count as one person, and only one copy is kept.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/duplicates.py
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from calls import Band, Library
from moments import OUT_DIR, WORKERS, Run

RATE, SECONDS, STEPS_PER_S = 16000, 60, 10
SAME = 0.95
SIZE = 2048


def envelope(key: str) -> np.ndarray | None:
    sound = Library().sound(key, 0, SECONDS, RATE)
    if len(sound) < 10 * RATE or not np.any(sound):
        return None
    db = Band(sound, RATE).db
    coarse = db[:len(db) // STEPS_PER_S * STEPS_PER_S].reshape(-1, 100 // STEPS_PER_S).mean(axis=1)
    return (coarse - coarse.mean()) / max(coarse.std(), 1e-6)


class Twins:
    """Offsets are tried coarsely for every pair, then the overlap at the
    best few is correlated properly."""

    WORTH_A_LOOK, TRIES = 0.5, 5
    SHORTEST = 8 * STEPS_PER_S

    def __init__(self, envelopes: dict[str, np.ndarray]):
        self.keys, self.envelopes = list(envelopes), envelopes
        self.length = np.array([len(envelopes[k]) for k in self.keys])
        self.spectra = np.array([np.fft.rfft(envelopes[k], SIZE) for k in self.keys], dtype=np.complex64)

    def pairs(self) -> list[tuple[str, str, float]]:
        found = []
        for at, key in enumerate(self.keys[:-1]):
            cross = np.fft.irfft(self.spectra[at + 1:] * np.conj(self.spectra[at]), SIZE, axis=1)
            cross /= np.minimum(self.length[at + 1:], self.length[at])[:, None]
            for other in np.flatnonzero(cross.max(axis=1) >= self.WORTH_A_LOOK):
                twin = self.keys[at + 1 + other]
                alike = max(self._alike(key, twin, int(lag)) for lag in cross[other].argsort()[-self.TRIES:])
                if alike >= SAME:
                    found.append((key, twin, round(alike, 3)))
        return found

    def _alike(self, key: str, twin: str, lag: int) -> float:
        a, b = self.envelopes[key], self.envelopes[twin]
        lag = lag - SIZE if lag > SIZE // 2 else lag
        a, b = (a, b[lag:]) if lag >= 0 else (a[-lag:], b)
        size = min(len(a), len(b))
        if size < max(self.SHORTEST, 0.5 * min(len(self.envelopes[key]), len(self.envelopes[twin]))):
            return 0.0
        a, b = a[:size], b[:size]
        return float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0


def main():
    gate = [row for row in json.loads((OUT_DIR / "gate.json").read_text()) if row["passed"]]
    uploader = {row["key"]: row["uploader"] for row in gate}
    keys = sorted(uploader)
    run, envelopes = Run("0323 — reposted clips", stages=["fingerprint"]), {}
    with run.stage("fingerprint") as stage, ProcessPoolExecutor(WORKERS) as pool:
        for done, (key, found) in enumerate(zip(keys, pool.map(envelope, keys, chunksize=8)), start=1):
            if found is not None:
                envelopes[key] = found
            if done % 50 == 0 or done == len(keys):
                stage.update(done, total=len(keys))
    pairs = Twins(envelopes).pairs()
    person = {name: name for name in uploader.values()}

    def root(name: str) -> str:
        while person[name] != name:
            name = person[name]
        return name

    for a, b, _ in pairs:
        person[root(uploader[a])] = root(uploader[b])
    dropped = sorted({max(a, b) for a, b, _ in pairs})
    (OUT_DIR / "duplicates.json").write_text(json.dumps(
        {"pairs": pairs, "dropped": dropped, "person": {name: root(name) for name in person}}, indent=1) + "\n")
    print(len(keys), "clips,", len(pairs), "matching pairs,", len(dropped), "dropped,",
          len({root(n) for n in person}), "people from", len(person), "uploaders")


if __name__ == "__main__":
    main()
