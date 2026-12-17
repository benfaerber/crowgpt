"""Find sound events around an onset and ask BirdNET, one at a time, whether each is a crow."""

from dataclasses import dataclass

import numpy as np
from scan import SR, BirdNet
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

HOP = SR // 100
SIZE = 2048
FREQ = np.fft.rfftfreq(SIZE, 1 / SR)
TAPER = np.hanning(SIZE).astype(np.float32)
FADE_S = 0.01
PAD_S = 0.03
MAX_CUT_S = 1.2


@dataclass(frozen=True)
class Gate:
    """How loud a peak must be, judged from the side before the onset only."""

    band: tuple[float, float] = (600.0, 4500.0)
    over_floor_db: float = 8.0
    under_top_db: float = 19.0
    prominence_db: float = 6.0
    spacing_s: float = 0.18
    shortest_s: float = 0.05


class Sound:
    """Decoded audio with its short-time power, in 10 ms steps."""

    def __init__(self, audio: np.ndarray, t0: float, t1: float, margin: float = 1.5):
        self.origin = max(0.0, t0 - margin)
        self.audio = audio[int(self.origin * SR):int((t1 + margin) * SR)]
        padded = np.pad(self.audio, SIZE // 2)
        frames = np.lib.stride_tricks.sliding_window_view(padded, SIZE)[::HOP]
        self.power = np.abs(np.fft.rfft(frames * TAPER, axis=1)).astype(np.float32) ** 2

    def envelope(self, band: tuple[float, float]) -> np.ndarray:
        inside = (FREQ >= band[0]) & (FREQ < band[1])
        return 10 * np.log10(uniform_filter1d(self.power[:, inside].sum(1).astype(float), 5) + 1e-10)

    def frame(self, t: float) -> int:
        return int(round((t - self.origin) * 100))

    def cut(self, start: float, end: float) -> np.ndarray:
        a = max(0, int((start - self.origin - PAD_S) * SR))
        piece = self.audio[a:int((min(end, start + MAX_CUT_S) - self.origin + PAD_S) * SR)].copy()
        fade = min(int(FADE_S * SR), len(piece) // 2)
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        piece[:fade] *= ramp
        piece[len(piece) - fade:] *= ramp[::-1]
        return piece


class EventFinder:
    """Energy peaks in one band. A louder later sound cannot move the gate."""

    def __init__(self, gate: Gate):
        self.gate = gate

    def __call__(self, sound: Sound, before: tuple[float, float], spans: list[tuple[float, float]]) -> np.ndarray:
        env = sound.envelope(self.gate.band)
        reference = env[sound.frame(before[0]):sound.frame(before[1])]
        floor, top = np.percentile(reference, [15, 99.5])
        line = max(floor + self.gate.over_floor_db, top - self.gate.under_top_db)
        peaks, _ = find_peaks(env, height=line, prominence=self.gate.prominence_db,
                              distance=int(self.gate.spacing_s * 100))
        rows = []
        for i, peak in enumerate(peaks):
            t = sound.origin + peak / 100
            if not any(a <= t < b for a, b in spans):
                continue
            left = peaks[i - 1] if i else 0
            right = peaks[i + 1] if i + 1 < len(peaks) else len(env) - 1
            edge = max(line, env[peak] - 12)
            a = self.edge(env, peak, left, edge, -1)
            b = self.edge(env, peak, right, edge, 1)
            if (b - a) / 100 >= self.gate.shortest_s:
                rows.append((sound.origin + a / 100, sound.origin + b / 100, t, env[peak], env[peak] - floor))
        return np.array(rows).reshape(-1, 5)

    @staticmethod
    def edge(env: np.ndarray, peak: int, limit: int, level: float, step: int) -> int:
        path = np.arange(peak, limit + step, step)
        below = np.flatnonzero(env[path] < level)
        return int(path[below[0]]) if len(below) else int(path[np.argmin(env[path])])


class CrowJudge:
    """BirdNET on one sound alone in three seconds of silence."""

    def __init__(self, species, net: BirdNet | None = None):
        self.species = species
        self.net = net or BirdNet()

    def __call__(self, sound: Sound, start: float, end: float, newcomers: np.ndarray) -> tuple[float, float, float]:
        piece = sound.cut(start, end)
        window = np.zeros(3 * SR, np.float32)
        at = (len(window) - len(piece)) // 2
        window[at:at + len(piece)] = piece
        scores, _ = self.net(window)
        corvus = scores[self.species.corvus].max()
        rest = scores[~self.species.corvus].max()
        return float(corvus), float(scores[newcomers].max()), float(rest)


class Shape:
    """What one caw sounds like: pitch, harshness and length, measured on its own cut."""

    NAMES = ("duration", "peak_hz", "flatness", "level_db")
    BAND = butter(4, (500, 4500), btype="band", fs=SR, output="sos")

    def __call__(self, sound: Sound, row: np.ndarray) -> tuple[float, float, float, float]:
        start, end, peak, _, over = row[:5]
        piece = sosfiltfilt(self.BAND, sound.cut(start, end))
        spectrum = np.abs(np.fft.rfft(piece * np.hanning(len(piece)), 8192)) ** 2
        hz = np.fft.rfftfreq(8192, 1 / SR)
        smooth = uniform_filter1d(spectrum, 9)
        low = (hz >= 500) & (hz <= 2500)
        wide = (hz >= 500) & (hz <= 4500)
        flat = np.exp(np.mean(np.log(spectrum[wide] + 1e-20))) / (np.mean(spectrum[wide]) + 1e-20)
        return end - start, float(hz[low][np.argmax(smooth[low])]), float(flat), float(over)
