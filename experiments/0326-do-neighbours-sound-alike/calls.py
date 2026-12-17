"""Find isolated calls in a 16 kHz track and measure them."""

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import uniform_filter1d

SR = 16000
HOP = 160
FPS = SR // HOP
WIDTH = 10.0
MIN_SNR = 15.0
SHORTEST, LONGEST = 8, 80
NAMES = [
    "duration",
    "peak_position",
    "pitch",
    "pitch_rise",
    "pitch_fall",
    "harmonic_contrast",
    "onset_spacing",
]


@dataclass
class Call:
    start: int
    stop: int
    peak: int
    level: float
    snr: float
    isolated: bool


class Loudness:
    """Level in the caw band every 10 ms."""

    WINDOW = 400
    LOW, HIGH = 700, 4000

    def __init__(self, y):
        frames = np.lib.stride_tricks.sliding_window_view(
            np.pad(y, (self.WINDOW // 2, self.WINDOW // 2)), self.WINDOW
        )[::HOP]
        window = np.hanning(self.WINDOW).astype("f4")
        power = np.empty((len(frames), self.WINDOW // 2 + 1), dtype="f4")
        for i in range(0, len(frames), 2000):
            spectrum = np.fft.rfft(frames[i : i + 2000] * window, axis=1)
            power[i : i + 2000] = np.abs(spectrum) ** 2
        self.power = power
        bins = slice(
            self.LOW * self.WINDOW // SR, self.HIGH * self.WINDOW // SR + 1
        )
        band = power[:, bins].sum(1)
        self.db = uniform_filter1d(10 * np.log10(band + 1e-9), 3, mode="nearest")
        live = self.db[self.db > -80]
        self.floor = float(np.percentile(live, 20)) if len(live) else 0.0


class CallFinder:
    """Stretches within 10 dB of a loudness peak, loudest first."""

    DIP = 3
    MARGIN = 5
    FLANK = 10

    def find(self, loudness):
        db, floor = loudness.db, loudness.floor
        free = np.ones(len(db), dtype=bool)
        calls = []
        order = np.argsort(-db, kind="stable")
        for peak in order:
            if db[peak] < floor + MIN_SNR:
                break
            if not free[peak]:
                continue
            start, stop = self._edges(db, peak)
            clash = not free[start:stop].all()
            free[max(0, start - self.DIP) : stop + self.DIP] = False
            if clash or not SHORTEST <= stop - start <= LONGEST:
                continue
            calls.append(
                Call(
                    start,
                    stop,
                    int(peak),
                    float(db[peak]),
                    float(db[peak] - floor),
                    self._alone(db, start, stop, db[peak]),
                )
            )
        return sorted(calls, key=lambda c: c.start)

    def _edges(self, db, peak):
        above = db >= db[peak] - WIDTH
        start = stop = peak
        while True:
            inside = np.flatnonzero(above[max(0, start - self.DIP) : start])
            if not len(inside):
                break
            start = max(0, start - self.DIP) + int(inside[0])
        while True:
            inside = np.flatnonzero(above[stop + 1 : stop + 1 + self.DIP])
            if not len(inside):
                break
            stop = stop + 1 + int(inside[-1])
        return int(start), int(stop) + 1

    def _alone(self, db, start, stop, level):
        before = db[max(0, start - self.MARGIN - self.FLANK) : start - self.MARGIN]
        after = db[stop + self.MARGIN : stop + self.MARGIN + self.FLANK]
        if start < self.MARGIN + self.FLANK or len(after) < self.FLANK:
            return False
        return bool(max(before.max(), after.max()) <= level - WIDTH - 2)


class PitchTracker:
    """Harmonic spacing from teeth of a comb against the valleys between them."""

    WINDOW = 640
    NFFT = 4096
    LOW, HIGH = 600, 3800
    CANDIDATES = np.geomspace(260, 950, 110)
    STEP_COST = 1.5

    def __init__(self):
        self.window = np.hanning(self.WINDOW)
        teeth = int(self.HIGH / self.CANDIDATES[0]) + 1
        k = np.arange(1, teeth + 1)
        at = self.CANDIDATES[:, None] * k
        self.valid = (at >= self.LOW) & (at <= self.HIGH)
        self.tooth = self._bins(at)
        self.left = self._bins(at - self.CANDIDATES[:, None] / 2)
        self.right = self._bins(at + self.CANDIDATES[:, None] / 2)
        self.weight = self.valid / self.valid.sum(1, keepdims=True)
        gap = np.abs(np.arange(110)[:, None] - np.arange(110)[None])
        self.cost = self.STEP_COST * np.maximum(0, gap - 2)

    def _bins(self, hz):
        return np.clip(np.round(hz * self.NFFT / SR).astype(int), 0, self.NFFT // 2)

    def track(self, y, start, stop):
        centres = np.arange(start, stop) * HOP
        half = self.WINDOW // 2
        padded = np.pad(y, (half, half))
        frames = np.stack([padded[c : c + self.WINDOW] for c in centres])
        spectrum = np.abs(np.fft.rfft(frames * self.window, self.NFFT, axis=1))
        db = 20 * np.log10(spectrum + 1e-7)
        contrast = db[:, self.tooth] - 0.5 * (db[:, self.left] + db[:, self.right])
        score = (np.clip(contrast, -20, 30) * self.weight).sum(2)
        path = self._best_path(score)
        return self.CANDIDATES[path], score[np.arange(len(path)), path]

    def _best_path(self, score):
        total = score[0].copy()
        back = np.zeros(score.shape, dtype=int)
        for t in range(1, len(score)):
            options = total[None] - self.cost
            back[t] = options.argmax(1)
            total = score[t] + options[np.arange(len(total)), back[t]]
        path = [int(total.argmax())]
        for t in range(len(score) - 1, 0, -1):
            path.append(back[t][path[-1]])
        return np.array(path[::-1])


class CallMeter:
    """The seven measures of one call, as numbers on additive scales."""

    MAX_INTERVAL = 150
    VOICED = 4.0

    def __init__(self):
        self.tracker = PitchTracker()

    def measure(self, y, call, onsets):
        hz, contrast = self.tracker.track(y, call.start, call.stop)
        semitones = 12 * np.log2(hz / 440)
        early, middle, late = np.array_split(np.arange(len(hz)), 3)
        voiced = contrast >= self.VOICED

        def pitch(part):
            part = part[voiced[part]]
            return np.median(semitones[part]) if len(part) >= 2 else np.nan

        a, b, c = pitch(early), pitch(middle), pitch(late)
        later = onsets[onsets > call.start]
        interval = later[0] - call.start if len(later) else np.inf
        return np.array(
            [
                np.log2(call.stop - call.start),
                (call.peak - call.start) / max(1, call.stop - call.start - 1),
                pitch(np.arange(len(hz))) if voiced.mean() >= 0.5 else np.nan,
                b - a,
                c - b,
                np.median(contrast),
                np.log2(interval) if interval <= self.MAX_INTERVAL else np.nan,
            ]
        )
