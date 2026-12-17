"""Hear every clip that ever holds two tracked birds: a crow-band level every
10 ms and BirdNET's corvid and human confidence every 1.5 s.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/sounds.py
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from paths import DATA_DIR, OUT_DIR, WORKERS, manifest

RATE = 48000
HOP = RATE // 100
MUSIC_CUT = 0.10
MAX_SECONDS = 300
SURVEY = DATA_DIR / "experiments" / "0129-dense-video-index" / "survey.json"
CORVID_GENERA = ("Corvus ", "Coloeus ")


def decode(path: str) -> np.ndarray:
    command = ["ffmpeg", "-v", "error", "-i", path, "-t", str(MAX_SECONDS), "-vn", "-ac", "1",
               "-ar", str(RATE), "-f", "f32le", "-"]
    raw = subprocess.run(command, capture_output=True, check=False).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


class Level:
    """Sound level in a band, in dB, one value every 10 ms."""

    def __init__(self, low: float, high: float):
        self.filter = butter(4, (low, high), btype="band", fs=RATE, output="sos")

    def of(self, audio: np.ndarray) -> np.ndarray:
        power = sosfiltfilt(self.filter, audio) ** 2
        frames = len(power) // HOP
        mean = power[:frames * HOP].reshape(frames, HOP).mean(axis=1)
        smooth = np.convolve(mean, np.ones(3) / 3, mode="same")
        return (10 * np.log10(np.maximum(smooth, 1e-12))).astype(np.float32)


class Ear:
    """BirdNET on the CPU, reduced to the two answers this needs."""

    HOP_S = 1.5

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        self.silence = open(os.devnull, "w")
        with contextlib.redirect_stdout(self.silence):
            self.analyzer = Analyzer()

    def windows(self, audio: np.ndarray) -> np.ndarray:
        """Rows of start, corvid confidence, human confidence, other-bird confidence."""
        from birdnetlib.main import RecordingBuffer

        with contextlib.redirect_stdout(self.silence), contextlib.redirect_stderr(self.silence):
            recording = RecordingBuffer(self.analyzer, audio, RATE, min_conf=0.05, overlap=3.0 - self.HOP_S)
            recording.analyze()
        count = max(1, int(np.ceil(len(audio) / RATE / self.HOP_S)))
        rows = np.zeros((count, 4), dtype=np.float32)
        rows[:, 0] = np.arange(count) * self.HOP_S
        for found in recording.detections:
            row = min(count - 1, int(round(found["start_time"] / self.HOP_S)))
            column = self._column(found)
            rows[row, column] = max(rows[row, column], found["confidence"])
        return rows

    @staticmethod
    def _column(found: dict) -> int:
        if found["scientific_name"].startswith(CORVID_GENERA):
            return 1
        return 2 if found["scientific_name"].startswith("Human") else 3


class Listener:
    FOLDER = OUT_DIR / "sounds"

    def __init__(self):
        self.ear = Ear()
        self.crow = Level(700, 4500)
        self.wide = Level(150, 10000)

    def hear(self, clip: dict) -> str:
        target = self.FOLDER / f"{clip['key']}.npz"
        if target.exists():
            return "kept"
        audio = decode(clip["audio"])
        if len(audio) < 5 * RATE:
            return "short"
        crow = self.crow.of(audio)
        if not self.worth_hearing(clip["key"], crow):
            return "no isolated sound with a bird in view"
        np.savez(target, crow=crow, wide=self.wide.of(audio), windows=self.ear.windows(audio))
        return "heard"

    @staticmethod
    def worth_hearing(key: str, crow: np.ndarray) -> bool:
        """Any sound that breaks the quiet while a tracked bird stands in shot,
        before asking whether a crow made it."""
        from events import AnySound, Scene

        sounds = AnySound(crow).isolated_calls()
        scene = Scene(key) if sounds else None
        return any(scene.holds(sound.onset) and scene.birds(sound.onset)[0] for sound in sounds)


def clips_with_company() -> list[dict]:
    clips = manifest()
    keys = [row["key"] for row in json.loads(SURVEY.read_text()) if row["most_birds"] >= 2]
    return [clips[key] for key in keys if clips[key]["audio"] and not is_musical(clips[key])]


def is_musical(clip: dict) -> bool:
    note = Path(clip["video"]).parent / "music.json"
    return note.exists() and float(json.loads(note.read_text()).get("fraction", 1.0)) > MUSIC_CUT


_listener = None


def start():
    global _listener
    _listener = Listener()


def hear(clip: dict) -> str:
    try:
        return _listener.hear(clip)
    except Exception as error:
        return f"failed: {type(error).__name__}"


def main():
    from crowgpt.progress import Run

    Listener.FOLDER.mkdir(parents=True, exist_ok=True)
    clips = clips_with_company()
    tally = {}
    run = Run("0320 listeners: hearing the clips", ["sounds"])
    with run.stage("sounds") as stage, ProcessPoolExecutor(WORKERS, initializer=start) as pool:
        waiting = [pool.submit(hear, clip) for clip in clips]
        for done, future in enumerate(as_completed(waiting), 1):
            tally[future.result()] = tally.get(future.result(), 0) + 1
            if done % 20 == 0 or done == len(clips):
                stage.update(done, total=len(clips), extra=str(tally))
    print(tally)


if __name__ == "__main__":
    sys.exit(main())
