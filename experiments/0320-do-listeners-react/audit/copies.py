"""Two checks on the files behind the kept calls: the same sound under two
people, and sound and picture that do not start together.

    nice data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/audit/copies.py
"""

from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from cached import CLIPS, Cache

RATE = 8000
ALIKE = 0.5
BAND = butter(4, (500, 3500), btype="band", fs=RATE, output="sos")


class Files:
    def __init__(self):
        self.cache = Cache()
        self.clips = {row["key"]: row for row in json.loads(CLIPS.read_text())}
        self.calls = defaultdict(list)
        for moment in self.cache.read():
            if moment.kind == "call":
                self.calls[moment.clip].append(moment)

    def waves(self, key: str) -> list[tuple]:
        """One second of sound from each call, scaled to unit length."""
        command = ["ffmpeg", "-v", "error", "-i", self.clips[key]["audio"], "-t", "300", "-vn", "-ac", "1", "-ar",
                   str(RATE), "-f", "f32le", "-"]
        audio = sosfiltfilt(BAND, np.frombuffer(subprocess.run(command, capture_output=True, check=False).stdout, np.float32))
        found = []
        for moment in self.calls[key]:
            start = max(0, int((self.cache.moments[moment.id]["at"] - 0.1) * RATE))
            piece = audio[start:start + RATE]
            piece = np.pad(piece, (0, RATE - len(piece)))
            found.append((moment, piece / (np.linalg.norm(piece) + 1e-9)))
        return found

    def start(self, path: str, stream: str) -> float:
        command = ["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=start_time", "-of", "csv=p=0", path]
        return float(subprocess.run(command, capture_output=True, text=True, check=False).stdout.split("\n")[0] or 0)

    def offset(self, key: str) -> float:
        clip = self.clips[key]
        return self.start(clip["video"], "v:0") - self.start(clip["audio"], "a:0")


def lookalikes(calls: list[tuple]) -> list[dict]:
    spectra = np.fft.rfft([wave for _, wave in calls], 2 * RATE)
    pairs = []
    for i in range(len(calls) - 1):
        match = np.abs(np.fft.irfft(spectra[i] * np.conj(spectra[i + 1:]), 2 * RATE)).max(axis=1)
        for j in np.flatnonzero(match > ALIKE):
            one, other = calls[i][0], calls[i + 1 + j][0]
            pairs.append({"match": round(float(match[j]), 2), "same_clip": one.clip == other.clip,
                          "same_person": one.person == other.person, "in_development": [one.develops, other.develops]})
    return pairs


def main():
    files = Files()
    with ThreadPoolExecutor(3) as pool:
        calls = [call for found in pool.map(files.waves, files.calls) for call in found]
        offsets = np.array(list(pool.map(files.offset, files.calls)))
    halves = [{m.person for m, _ in calls if m.develops == side} for side in (True, False)]
    result = {"calls_compared": len(calls), "lookalikes": lookalikes(calls), "people_in_both_halves": len(halves[0] & halves[1]),
              "clips": len(offsets), "median_offset_s": round(float(np.median(offsets)), 3),
              "over_0.05_s": int((np.abs(offsets) > 0.05).sum()), "largest_offset_s": round(float(np.abs(offsets).max()), 3)}
    (Path(__file__).parent / "copies.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
