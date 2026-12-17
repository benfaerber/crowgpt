"""The crow calls in the seconds either side of a moment, measured the same
way on both sides.

The excerpt is cut so the moment sits on the edge between two BirdNET windows
and no window holds sound from both sides. BirdNET says which windows hold a
crow; a counter finds the calls inside them.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import warnings
from dataclasses import asdict, dataclass
from pathlib import Path

import librosa
import numpy as np
from scipy.signal import butter, find_peaks, sosfiltfilt

from moments import DATA_DIR, INDEX_DIR, REPO

warnings.filterwarnings("ignore")
sys.path.insert(0, str(REPO / "experiments" / "0103-caw-level-and-posture-controls"))
sys.path.insert(0, str(REPO / "experiments" / "0128-flying-vs-perched-caller"))
from extract_caws import extract_caw_44d, segment_caws_in_windows  # noqa: E402
from extract_perch_and_fwhm import _caw_fwhm  # noqa: E402

BIRDNET_RATE, RATE = 48000, 22050
REACH_S, WINDOW_S, HOP_S, GUARD_S = 9.0, 3.0, 1.5, 0.5
FEWEST_S = 6.0
CROW, PERSON = 0.25, 0.25
F0_MEDIAN, HARMONIC_RATIO = 3, 13
RAPTORS = ("owl", "hawk", "eagle", "falcon", "buzzard", "goshawk", "kestrel", "osprey", "kite", "merlin")


class Band:
    """700-4500 Hz loudness every 10 ms, in dB."""

    STEP_S = 0.010

    def __init__(self, sound: np.ndarray, rate: int):
        sos = butter(4, [700, 4500], btype="band", fs=rate, output="sos")
        hop = int(round(self.STEP_S * rate))
        loud = librosa.feature.rms(y=sosfiltfilt(sos, sound).astype(np.float32), frame_length=2 * hop, hop_length=hop)[0]
        loud = np.convolve(loud, np.ones(3) / 3, mode="same")
        self.db = 20 * np.log10(np.maximum(loud, 1e-6))

    def peak(self, onset: float, offset: float) -> float:
        return float(self.db[int(onset / self.STEP_S):int(offset / self.STEP_S) + 1].max())


class ClipLevelCounter:
    """A call is a hump in the crow band, 80-700 ms wide six decibels below
    its top, standing clear of one floor taken over the whole excerpt."""

    def __init__(self, clear_db=8.0, prominence_db=6.0, spacing_s=0.15):
        self.clear_db, self.prominence_db, self.spacing_s = clear_db, prominence_db, spacing_s

    def calls(self, sound: np.ndarray, band: Band, windows: list[tuple[float, float]]) -> list[tuple[float, float]]:
        alive = band.db > -100
        if not alive.any():
            return []
        floor = np.percentile(band.db[alive], 20)
        peaks, _ = find_peaks(band.db, height=floor + self.clear_db, prominence=self.prominence_db,
                              distance=int(self.spacing_s / Band.STEP_S))
        found = []
        for peak in peaks:
            if not any(start <= peak * Band.STEP_S < stop for start, stop in windows):
                continue
            edge = band.db[peak] - 6.0
            left, right = peak, peak
            while left > 0 and band.db[left] > edge:
                left -= 1
            while right < len(band.db) - 1 and band.db[right] > edge:
                right += 1
            onset, offset = left * Band.STEP_S, right * Band.STEP_S
            if 0.08 <= offset - onset <= 0.70 and (not found or onset >= found[-1][1]):
                found.append((onset, offset))
        return found


class WindowLevelCounter:
    """0103's segmenter, which sets its threshold afresh in every window."""

    def calls(self, sound: np.ndarray, band: Band, windows: list[tuple[float, float]]) -> list[tuple[float, float]]:
        kept = []
        for caw in segment_caws_in_windows(sound, RATE, windows, max_caws=10 ** 6):
            if not kept or caw["onset"] >= kept[-1][1]:
                kept.append((caw["onset"], caw["offset"]))
        return kept


@dataclass
class Heard:
    reach: float
    windows: list[dict]
    calls: list[dict]
    calls_by_window: list[dict]
    floors_db: list[float]

    def row(self) -> dict:
        return asdict(self)


class Library:
    """Clips by key, and their sound."""

    def __init__(self):
        self.clips = {clip["key"]: clip for clip in json.loads((INDEX_DIR / "manifest.json").read_text())}
        self.listed = {}

    def music_share(self, key: str) -> float:
        """How much of a clip a music detector marked, from the note kept
        beside the clip or in its folder's list. Unknown counts as all."""
        video = Path(self.clips[key]["video"])
        beside, listing = video.parent / "music.json", video.parent.parent / "music.jsonl"
        if beside.exists():
            return float(json.loads(beside.read_text()).get("fraction", 1.0))
        if listing not in self.listed:
            rows = map(json.loads, listing.read_text().splitlines()) if listing.exists() else ()
            self.listed[listing] = {row["id"]: row["fraction"] for row in rows}
        return self.listed[listing].get(video.stem, 1.0)

    def sound(self, key: str, start: float, seconds: float, rate: int = BIRDNET_RATE) -> np.ndarray:
        clip = self.clips[key]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", clip["audio"] or clip["video"],
                              "-t", f"{seconds:.3f}", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"],
                             capture_output=True).stdout
        return np.frombuffer(raw, dtype=np.float32).copy()


class Ear:
    """BirdNET, held by one process."""

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        self.quiet = open(os.devnull, "w")
        with contextlib.redirect_stdout(self.quiet), contextlib.redirect_stderr(self.quiet):
            self.analyzer = Analyzer()

    def hear(self, sound: np.ndarray, reach: float) -> Heard:
        """`sound` runs from `reach` seconds before the moment to `reach` after."""
        windows = self.windows(sound, reach)
        return Heard(reach, windows, self.calls(sound, reach, windows, ClipLevelCounter()),
                     self.calls(sound, reach, windows, WindowLevelCounter(), features=False),
                     self.floors(sound, reach))

    @staticmethod
    def floors(sound: np.ndarray, reach: float) -> list[float]:
        """The quiet level in the crow band on each side."""
        db, middle = Band(sound, BIRDNET_RATE).db, int(reach / Band.STEP_S)
        return [round(float(np.percentile(side, 20)), 2) for side in (db[:middle], db[middle:])]

    def calls(self, sound: np.ndarray, reach: float, windows: list[dict], counter, features: bool = True) -> list[dict]:
        low = librosa.resample(sound, orig_sr=BIRDNET_RATE, target_sr=RATE).astype(np.float32)
        band = Band(low, RATE)
        crow = [(w["start"] + reach, w["end"] + reach) for w in windows if w["crow"] >= CROW]
        return [self._measure(low, band, onset, offset, reach, features)
                for onset, offset in (counter.calls(low, band, crow) if crow else [])]

    def windows(self, sound: np.ndarray, reach: float) -> list[dict]:
        """Windows on each side separately, so none straddles the moment."""
        middle = int(reach * BIRDNET_RATE)
        return self._side(sound[:middle], -reach) + self._side(sound[middle:], 0.0)

    def _side(self, sound: np.ndarray, offset: float) -> list[dict]:
        from birdnetlib import RecordingBuffer

        with contextlib.redirect_stdout(self.quiet), contextlib.redirect_stderr(self.quiet):
            recording = RecordingBuffer(self.analyzer, sound, BIRDNET_RATE, min_conf=0.05, overlap=WINDOW_S - HOP_S)
            recording.analyze()
        starts = np.arange(0, len(sound) / BIRDNET_RATE - WINDOW_S + 0.01, HOP_S)
        rows = {round(float(start), 2): {"start": round(float(start) + offset, 2), "end": round(float(start) + offset + WINDOW_S, 2),
                                         "crow": 0.0, "person": 0.0, "raptor": 0.0} for start in starts}
        for detection in recording.detections or []:
            row = rows.get(round(float(detection["start_time"]), 2))
            kind = self._kind(detection)
            if row and kind:
                row[kind] = max(row[kind], round(float(detection["confidence"]), 3))
        return list(rows.values())

    @staticmethod
    def _kind(detection: dict) -> str | None:
        scientific = (detection.get("scientific_name") or "").lower()
        common = (detection.get("common_name") or "").lower()
        if scientific.startswith("corvus ") or common == "eurasian jackdaw":
            return "crow"
        if common.startswith("human"):
            return "person"
        return "raptor" if any(name in common for name in RAPTORS) else None

    @staticmethod
    def _measure(sound, band, onset, offset, reach, features) -> dict:
        row = {"onset": round(onset - reach, 3), "offset": round(offset - reach, 3), "db": round(band.peak(onset, offset), 2)}
        if features:
            wide = extract_caw_44d(sound[int(onset * RATE):int(offset * RATE)], RATE)
            row |= {"fwhm_s": round(float(_caw_fwhm(sound, RATE, onset, offset)), 4),
                    "f0": round(float(wide[F0_MEDIAN]), 1), "harmonic": round(float(wide[HARMONIC_RATIO]), 4)}
        return row


def count(calls: list[dict], reach: float) -> tuple[int, int]:
    """Whole calls before and after, leaving out the half second around the moment."""
    before = sum(-reach <= call["onset"] and call["offset"] <= -GUARD_S for call in calls)
    after = sum(GUARD_S <= call["onset"] and call["offset"] <= reach for call in calls)
    return int(before), int(after)
