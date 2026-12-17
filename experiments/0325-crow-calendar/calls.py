"""Find separate calls in a waveform and measure each one relative to its own peak."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.fft import irfft, rfft
from scipy.ndimage import percentile_filter, uniform_filter1d
from scipy.signal import butter, find_peaks, sosfilt

SR = 16000
HOP = 80
FRAME = 512
BAND = (500.0, 4500.0)
PITCH_RANGE = (350.0, 900.0)
MIN_SNR = 15.0
DROP = 10.0


@dataclass
class Call:
    start: float
    end: float
    peak_time: float
    peak_db: float
    snr: float
    duration_ms: float
    pitch_hz: float
    tonality: float
    centroid_hz: float
    isolated: bool


class Envelope:
    """Crow-band level every 5 ms, with a local noise floor."""

    def __init__(self, wave: np.ndarray):
        padded = np.pad(np.asarray(wave, dtype=np.float32), FRAME // 2)
        frames = np.lib.stride_tricks.sliding_window_view(padded, FRAME)[::HOP]
        frequency = np.fft.rfftfreq(FRAME, 1 / SR)
        self.inside = (frequency >= BAND[0]) & (frequency <= BAND[1])
        self.frequency = frequency[self.inside]
        window = np.hanning(FRAME).astype(np.float32)
        self.power = np.concatenate([
            np.abs(rfft(frames[i:i + 4000] * window, axis=1)[:, self.inside]) ** 2
            for i in range(0, len(frames), 4000)])
        self.db = 10 * np.log10(np.maximum(uniform_filter1d(self.power.sum(1).astype(float), 5), 1e-12))
        half_rate = self.db[::10]
        floor = percentile_filter(half_rate, 10, size=min(81, 2 * (len(half_rate) // 2) + 1), mode="nearest")
        self.floor = np.repeat(floor, 10)[:len(self.db)]


class CallMeter:
    """Isolated calls of one recording. Every measure is taken within 10 dB of the call's own peak."""

    def __init__(self, wave: np.ndarray):
        self.wave = np.asarray(wave, dtype=np.float32)
        self.envelope = Envelope(self.wave)
        self.filtered = sosfilt(butter(4, [300, 5000], btype="bandpass", fs=SR, output="sos"), self.wave)

    def _spans(self) -> list[tuple[int, int, int]]:
        db, floor = self.envelope.db, self.envelope.floor
        peaks, _ = find_peaks(db, height=floor + MIN_SNR, prominence=8, distance=8)
        taken = np.zeros(len(db), bool)
        spans = []
        for peak in sorted(peaks, key=lambda p: -db[p]):
            if taken[peak]:
                continue
            above = db >= db[peak] - DROP
            start = self._edge(above, peak, -1)
            end = self._edge(above, peak, 1)
            if taken[start:end + 1].any():
                continue
            taken[start:end + 1] = True
            spans.append((start, end + 1, int(peak)))
        return sorted(spans)

    @staticmethod
    def _edge(above: np.ndarray, peak: int, step: int, bridge: int = 8) -> int:
        edge = cursor = peak
        while 0 <= cursor + step < len(above) and abs(cursor + step - edge) <= bridge:
            cursor += step
            if above[cursor]:
                edge = cursor
        return edge

    def _periodicity(self, start: int, end: int) -> tuple[float, float]:
        """Harmonic spacing and peak autocorrelation, energy weighted over 40 ms frames."""
        size = 640
        centres = np.arange(start, end) * HOP
        if len(centres) > 60:
            centres = centres[::2]
        padded = np.pad(self.filtered, size)
        frames = np.stack([padded[c + size // 2:c + size // 2 + size] for c in centres]).astype(float)
        window = np.hanning(size)
        energy = np.mean(frames ** 2, axis=1) + 1e-15
        spectrum = np.abs(rfft(frames * window, n=2048, axis=1)) ** 2
        fine = 4
        raw = irfft(spectrum, n=2048 * fine, axis=1)[:, :size * fine // 2]
        own = irfft(np.abs(rfft(window, n=2048)) ** 2, n=2048 * fine)[:size * fine // 2]
        correlation = raw / raw[:, :1].clip(1e-15) / (own / own[0])
        low, high = int(fine * SR / PITCH_RANGE[1]), int(np.ceil(fine * SR / PITCH_RANGE[0]))
        search = correlation[:, low:high + 1]
        local = np.zeros_like(search, bool)
        local[:, 1:-1] = (search[:, 1:-1] >= search[:, :-2]) & (search[:, 1:-1] >= search[:, 2:])
        strong = local & (search >= 0.9 * search.max(axis=1, keepdims=True))
        best = np.where(strong.any(axis=1), strong.argmax(axis=1), search.argmax(axis=1))
        strength = search[np.arange(len(best)), best].clip(0, 1)
        pitch = fine * SR / (low + best)
        tonality = float(np.average(strength, weights=energy))
        voiced = strength >= 0.5
        if energy[voiced].sum() < 0.3 * energy.sum():
            return float("nan"), tonality
        order = np.argsort(pitch[voiced])
        cumulative = np.cumsum(energy[voiced][order])
        return float(pitch[voiced][order][np.searchsorted(cumulative, cumulative[-1] / 2)]), tonality

    def _centroid(self, start: int, end: int) -> float:
        spectrum = self.envelope.power[start:end].sum(0)
        return float(spectrum @ self.envelope.frequency / max(spectrum.sum(), 1e-15))

    def calls(self) -> list[Call]:
        db, floor = self.envelope.db, self.envelope.floor
        spans = self._spans()
        out = []
        for i, (start, end, peak) in enumerate(spans):
            gap_before = start - spans[i - 1][1] if i else start
            gap_after = spans[i + 1][0] - end if i + 1 < len(spans) else len(db) - end
            pitch, tonality = self._periodicity(start, end)
            out.append(Call(
                start=start * HOP / SR, end=end * HOP / SR, peak_time=peak * HOP / SR,
                peak_db=float(db[peak]), snr=float(db[peak] - floor[peak]),
                duration_ms=(end - start) * 1000 * HOP / SR, pitch_hz=pitch, tonality=tonality,
                centroid_hz=self._centroid(start, end),
                isolated=bool(min(gap_before, gap_after) >= 20)))
        return out

    def quiet(self, count: int = 8, width: int = 40) -> list[dict]:
        """The same spectral measures on 200 ms patches with no call nearby."""
        busy = np.zeros(len(self.envelope.db), bool)
        for start, end, _ in self._spans():
            busy[max(0, start - 40):end + 60] = True
        starts = [s for s in range(0, len(busy) - width, width) if not busy[s:s + width].any()]
        chosen = [starts[i] for i in np.linspace(0, len(starts) - 1, min(count, len(starts))).astype(int)] if starts else []
        out = []
        for s in chosen:
            pitch, tonality = self._periodicity(s, s + width)
            out.append({"pitch_hz": pitch, "tonality": tonality, "centroid_hz": self._centroid(s, s + width),
                        "level_db": float(self.envelope.db[s:s + width].mean())})
        return out

    def table(self) -> dict[str, list]:
        calls = [asdict(c) for c in self.calls()]
        return {k: [c[k] for c in calls] for k in (calls[0] if calls else ())}
