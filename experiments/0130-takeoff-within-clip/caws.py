"""Every caw in the steady clips, measured, with no knowledge of the video.

BirdNET says which three-second windows hold a crow; 0103's segmenter finds
the caws inside them; each caw gets 0128's half-maximum width, 0103's
duration, pitch and harmonic ratio, its loudness over the window's floor, and
0109's crowd score for the window.

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0130-takeoff-within-clip/caws.py
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import joblib
import librosa
import numpy as np
import soundfile
from scipy.signal import butter, filtfilt

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0130-takeoff-within-clip"
MANIFEST = DATA_DIR / "experiments" / "0129-dense-video-index" / "manifest.json"
COUNT_HEAD = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
sys.path.insert(0, str(REPO / "experiments" / "0103-caw-level-and-posture-controls"))
sys.path.insert(0, str(REPO / "experiments" / "0128-flying-vs-perched-caller"))
from crowgpt.progress import Run  # noqa: E402
import extract_caws as caw_level  # noqa: E402
from extract_perch_and_fwhm import _caw_fwhm as half_maximum_width  # noqa: E402

MAX_SECONDS = 300
CORVUS_CONFIDENCE = 0.25
RATE = 22050
F0_MEDIAN, HARMONIC_RATIO = 3, 13
EDGE_S = 0.06
REPORT_EVERY_S = 20
QUIETEST = 1e-4


class CrowBand:
    """The 700-4500 Hz loudness of a clip, every 10 ms."""

    def __init__(self, sound: np.ndarray):
        b, a = butter(4, [700.0 / (RATE / 2), 4500.0 / (RATE / 2)], btype="band")
        hop = int(round(0.010 * RATE))
        self.per_second = RATE / hop
        self.envelope = librosa.feature.rms(y=filtfilt(b, a, sound).astype(np.float32),
                                            frame_length=hop * 2, hop_length=hop)[0]

    def over_floor_db(self, onset: float, offset: float, window: tuple[float, float]) -> float:
        caw = self.envelope[int(onset * self.per_second):int(offset * self.per_second) + 1]
        around = self.envelope[int(window[0] * self.per_second):int(window[1] * self.per_second)]
        if not len(caw) or not len(around):
            return 0.0
        floor = max(float(np.percentile(around, 10)), QUIETEST)
        return round(20.0 * float(np.log10(max(float(caw.max()), QUIETEST) / floor)), 2)


class Listener:
    """One worker's BirdNET and crowd head, and what they make of a clip."""

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        self.quiet = open(os.devnull, "w")
        with contextlib.redirect_stdout(self.quiet), contextlib.redirect_stderr(self.quiet):
            self.analyzer = Analyzer()
        self.crowd = joblib.load(COUNT_HEAD)

    def hear(self, clip: dict) -> dict:
        try:
            return {"key": clip["key"], **self._hear(clip["audio"] or clip["video"])}
        except Exception as problem:
            return {"key": clip["key"], "error": str(problem)[:200], "windows": [], "caws": []}

    def _hear(self, source: str) -> dict:
        from birdnetlib import Recording

        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", source, "-ac", "1", "-ar", "48000",
                                   "-t", str(MAX_SECONDS), wav.name],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            heard, rate = soundfile.read(wav.name, dtype="float32")
            with contextlib.redirect_stdout(self.quiet), contextlib.redirect_stderr(self.quiet):
                recording = Recording(self.analyzer, wav.name, min_conf=0.05)
                recording.analyze()
                recording.extract_embeddings()
        windows = self._crow_windows(recording)
        if not windows:
            return {"error": "", "seconds": round(len(heard) / rate, 2), "windows": [], "caws": []}
        sound = librosa.resample(heard, orig_sr=rate, target_sr=RATE).astype(np.float32)
        band = CrowBand(sound)
        spans = [(w["start"], w["end"]) for w in windows]
        found = caw_level.segment_caws_in_windows(sound, RATE, spans, max_caws=10 ** 6)
        return {"error": "", "seconds": round(len(heard) / rate, 2), "windows": windows,
                "caws": [self._measure(sound, band, caw, windows) for caw in found]}

    def _crow_windows(self, recording) -> list[dict]:
        crow, other = {}, set()
        for detection in recording.detections or []:
            window = (round(float(detection["start_time"]), 2), round(float(detection["end_time"]), 2))
            if self._is_crow(detection):
                crow[window] = max(crow.get(window, 0.0), float(detection["confidence"]))
            else:
                other.add(window)
        windows = []
        for segment in recording.embeddings or []:
            window = (round(float(segment["start_time"]), 2), round(float(segment["end_time"]), 2))
            embedding = np.asarray(segment["embeddings"], dtype=np.float32)
            if crow.get(window, 0.0) < CORVUS_CONFIDENCE or not np.isfinite(embedding).all():
                continue
            several = float(self.crowd.predict_proba(embedding.reshape(1, -1))[0, 1])
            windows.append({"start": window[0], "end": window[1], "confidence": round(crow[window], 3),
                            "p_several": round(several, 4), "only_crow": window not in other})
        return windows

    @staticmethod
    def _is_crow(detection: dict) -> bool:
        scientific = (detection.get("scientific_name") or "").lower()
        return scientific.startswith("corvus ") or (detection.get("common_name") or "").lower() == "eurasian jackdaw"

    @staticmethod
    def _measure(sound: np.ndarray, band: CrowBand, caw: dict, windows: list[dict]) -> dict:
        onset, offset = float(caw["onset"]), float(caw["offset"])
        window = next((w for w in windows if w["start"] - 0.01 <= onset and offset <= w["end"] + 0.01), windows[0])
        features = caw_level.extract_caw_44d(sound[int(onset * RATE):int(offset * RATE)], RATE)
        return {
            "onset": onset,
            "offset": offset,
            "dur_s": float(caw["dur"]),
            "fwhm_s": float(half_maximum_width(sound, RATE, onset, offset)),
            "f0_med_hz": round(float(features[F0_MEDIAN]), 1),
            "harmonic_ratio": round(float(features[HARMONIC_RATIO]), 4),
            "snr_db": band.over_floor_db(onset, offset, (window["start"], window["end"])),
            "p_several": window["p_several"],
            "only_crow": window["only_crow"],
            "touches_edge": onset <= window["start"] + EDGE_S or offset >= window["end"] - EDGE_S,
        }


class Caws:
    PATH = OUT_DIR / "caws.json"

    def __init__(self, by_clip: dict[str, dict]):
        self.by_clip = by_clip

    @classmethod
    def load(cls) -> "Caws":
        return cls(json.loads(cls.PATH.read_text()))

    def whole(self, key: str) -> list[dict]:
        """A clip's caws, leaving out any cut short by the edge of its window."""
        return [caw for caw in self.by_clip.get(key, {}).get("caws", []) if not caw["touches_edge"]]


_listener = None


def _start():
    global _listener
    _listener = Listener()


def _hear(clip: dict) -> dict:
    return _listener.hear(clip)


def main():
    wanted = {clip["key"] for clip in json.loads((OUT_DIR / "candidates.json").read_text())}
    clips = [clip for clip in json.loads(MANIFEST.read_text()) if clip["key"] in wanted]
    seconds = {clip["key"]: min(clip["duration_s"], MAX_SECONDS) for clip in clips}
    total = round(sum(seconds.values()))
    clips.sort(key=lambda clip: -seconds[clip["key"]])
    run = Run("0130 — caws in the steady clips", stages=["listen"])
    heard, done, written = {}, 0.0, time.monotonic()
    with run.stage("listen") as stage, ProcessPoolExecutor(24, initializer=_start) as pool:
        stage.update(0, total=total, extra="seconds of audio")
        for future in as_completed([pool.submit(_hear, clip) for clip in clips]):
            row = future.result()
            heard[row.pop("key")] = row
            done += seconds[next(reversed(heard))]
            if time.monotonic() - written >= REPORT_EVERY_S or len(heard) == len(clips):
                stage.update(round(done), total=total, extra=f"{len(heard)} of {len(clips)} clips")
                written = time.monotonic()
    Caws.PATH.write_text(json.dumps(heard) + "\n")
    failed = sum(1 for row in heard.values() if row["error"])
    with_caws = sum(1 for row in heard.values() if row["caws"])
    print(f"{len(heard)} clips heard, {failed} unreadable, {with_caws} with caws, "
          f"{sum(len(row['caws']) for row in heard.values())} caws")


if __name__ == "__main__":
    main()
