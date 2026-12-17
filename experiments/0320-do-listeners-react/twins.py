"""Finds the same sound posted twice. Calls whose coarse pictures look alike are
compared again wave against wave; only a match there makes a twin.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/twins.py
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt

from paths import load, manifest, save
from sounds import RATE, decode

ALIKE = 0.85
SAME_WAVE = 0.6


class Waves:
    def __init__(self):
        self.clips = manifest()
        self.moments = {moment["id"]: moment for moment in load("moments.json")}
        self.filter = butter(4, (500, 5000), btype="band", fs=RATE, output="sos")
        self.kept = {}

    def around(self, name: str, before: float, after: float) -> np.ndarray:
        moment = self.moments[name]
        if moment["clip"] not in self.kept:
            self.kept[moment["clip"]] = sosfiltfilt(self.filter, decode(self.clips[moment["clip"]]["audio"])).astype(np.float32)
        first, last = (int((moment["at"] + shift) * RATE) for shift in (-before, after))
        return self.kept[moment["clip"]][max(0, first):last]

    def match(self, one: str, other: str) -> float:
        short, long = self.around(one, 0.1, 1.0), self.around(other, 0.4, 1.3)
        energy = np.sqrt(np.convolve(long ** 2, np.ones(len(short)), mode="valid")) if len(long) >= len(short) else [0]
        if min(np.max(energy), np.linalg.norm(short)) < 1e-6:
            return 0.0
        overlap = fftconvolve(long, short[::-1], mode="valid")
        return float(np.max(np.abs(overlap) / np.maximum(energy * np.linalg.norm(short), 1e-9)))


def main():
    heard, waves = load("calls.json"), Waves()
    names = list(heard)
    prints = np.array([heard[name]["print"] for name in names])
    found = []
    for i, j in zip(*np.nonzero(np.triu(prints @ prints.T, 1) > ALIKE)):
        one, other = names[i], names[j]
        if waves.moments[one]["clip"] != waves.moments[other]["clip"]:
            found.append([one, other, round(waves.match(one, other), 3)])
    values = np.array([row[2] for row in found])
    print(len(found), "lookalikes; wave match", np.histogram(values, bins=np.linspace(0, 1, 11))[0])
    save("twins.json", [row for row in found if row[2] >= SAME_WAVE])


if __name__ == "__main__":
    main()
