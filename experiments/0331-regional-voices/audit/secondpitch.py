"""A pitch reading that shares nothing with the experiment's comb tracker.

The experiment reads harmonic spacing from the spectrum and follows it through
the call. This reads the repeat period straight from the waveform: around each
call's loudest moment, the lag at which the band-passed sound best matches
itself, between 1/950 and 1/260 of a second.
"""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
from crowtable import MEASURED, ROOT, SCRATCH, cached
from scipy.signal import butter, sosfiltfilt

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

RATE, HOP = 16000, 160
WORKERS = 8
TARGET = SCRATCH / "second-pitch.pkl"


class PeriodReader:
    """Repeat period of a harsh call, from the waveform's match with itself."""

    WINDOW = 800
    LOW_HZ, HIGH_HZ = 260, 950
    OFFSETS = (-480, -240, 0, 240, 480)
    CLEAR = 0.35

    def __init__(self):
        self.band = butter(4, [300, 4500], "bandpass", fs=RATE, output="sos")
        self.shortest = int(np.floor(RATE / self.HIGH_HZ))
        self.longest = int(np.ceil(RATE / self.LOW_HZ))

    def period(self, frame):
        frame = frame - frame.mean()
        size = len(frame)
        spectrum = np.fft.rfft(frame * np.hanning(size), 2 * size)
        match = np.fft.irfft(np.abs(spectrum) ** 2)[: self.longest + 2]
        if match[0] <= 0:
            return np.nan, 0.0
        match = match / match[0]
        lags = np.arange(self.shortest, self.longest + 1)
        inside = match[lags]
        tops = np.flatnonzero((inside[1:-1] >= inside[:-2]) & (inside[1:-1] >= inside[2:])) + 1
        if not len(tops):
            return np.nan, 0.0
        pick = tops[np.argmax(inside[tops])]
        a, b, c = match[lags[pick] - 1], match[lags[pick]], match[lags[pick] + 1]
        shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
        return lags[pick] + shift, float(b)

    def read(self, y, peak_frame):
        centre = peak_frame * HOP
        found = []
        for offset in self.OFFSETS:
            start = centre + offset - self.WINDOW // 2
            if start < 0 or start + self.WINDOW > len(y):
                continue
            lag, clear = self.period(y[start : start + self.WINDOW])
            if clear >= self.CLEAR and np.isfinite(lag):
                found.append(12 * np.log2(RATE / lag / 440))
        return float(np.median(found)) if len(found) >= 3 else np.nan

    def recording(self, rid, peaks):
        y, rate = sf.read(MEASURED / "clips" / f"{rid}.calls.flac", dtype="float32")
        assert rate == RATE
        y = sosfiltfilt(self.band, y)
        return np.array([self.read(y, p) for p in peaks])


READER = None


def start():
    global READER
    READER = PeriodReader()


def one(job):
    rid, peaks = job
    return rid, READER.recording(rid, peaks)


def stored():
    return pickle.loads(TARGET.read_bytes())


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    done = {i for i, m in cached("measured").items() if not m["refused"]}
    jobs = [(i, row["peaks"]) for i, row in cached("parts").items() if i in done]
    out = {}
    with (
        Run("0331 audit: second pitch reading", ["read"]).stage("read") as stage,
        ProcessPoolExecutor(WORKERS, initializer=start) as pool,
    ):
        for n, (rid, values) in enumerate(pool.map(one, jobs, chunksize=40), 1):
            out[rid] = values
            if n % 200 == 0 or n == len(jobs):
                stage.update(n, len(jobs))
    TARGET.write_bytes(pickle.dumps(out))
    have = np.mean([np.isfinite(v).any() for v in out.values()])
    print(len(out), "recordings read;", round(float(have), 3), "have a reading")


if __name__ == "__main__":
    main()
