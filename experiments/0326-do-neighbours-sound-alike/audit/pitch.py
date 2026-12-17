"""Two direct pitch readings of each call, sharing nothing with the experiment's comb tracker.

fundamental: the strongest narrow peak between 400 and 950 Hz, where the first partial lies.
partials: the gap between the two strongest narrow peaks between 950 and 2800 Hz.
"""

import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
from rebuild import CACHE, cached
from scipy.ndimage import median_filter
from scipy.signal import find_peaks

SR, NFFT, FRAME = 16000, 8192, 640


class Reader:
    def __init__(self):
        self.hz = np.arange(NFFT // 2 + 1) * SR / NFFT
        self.window = np.hanning(FRAME)

    def frame(self, y, at):
        a = at - FRAME // 2
        if a < 0 or a + FRAME > len(y):
            return None
        return 10 * np.log10(np.abs(np.fft.rfft(y[a:a + FRAME] * self.window, NFFT)) ** 2 + 1e-12)

    def peaks(self, db, low, high):
        band = (self.hz >= low) & (self.hz <= high)
        part = db[band]
        lift = part - median_filter(part, 301, mode="nearest")
        at, info = find_peaks(part, prominence=6, width=8)
        return self.hz[band][at], part[at], lift[at]

    def read(self, y, peak):
        first, gap = [], []
        for shift in (-320, -160, 0, 160, 320):
            db = self.frame(y, peak + shift)
            if db is None:
                continue
            hz, level, _ = self.peaks(db, 400, 950)
            if len(hz):
                first.append(hz[np.argmax(level)])
            hz, level, _ = self.peaks(db, 950, 2800)
            if len(hz) >= 2:
                two = hz[np.argsort(level)[-2:]]
                gap.append(abs(two[1] - two[0]))
        return [np.median(v) if len(v) >= 3 else np.nan for v in (first, gap)]


TOOL = Reader()


def job(task):
    rid, peaks = task
    y, rate = sf.read(CACHE / "clips" / f"{rid}.calls.flac", dtype="float32")
    assert rate == SR
    return rid, np.array([TOOL.read(y, p * 160) for p in peaks[:12]])


if __name__ == "__main__":
    tasks = [(i, r["peaks"]) for i, r in cached("parts").items()]
    with ProcessPoolExecutor(3) as pool:
        out = dict(pool.map(job, tasks, chunksize=50))
    (CACHE / "audit-pitch.pkl").write_bytes(pickle.dumps(out))
    print(len(out), "recordings;", np.mean([np.isfinite(v).any(0) for v in out.values()], 0), "have each reading")
