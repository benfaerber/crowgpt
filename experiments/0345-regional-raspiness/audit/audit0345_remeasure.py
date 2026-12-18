"""Part B: every call measured again from its clip, with views of roughness that distance, echo and pitch touch differently."""

import pickle
from multiprocessing import Pool

import numpy as np
from audit0345_data import CACHES, AuditRows
from calls import HOP, SR, CallFinder, PitchTracker
from measure import Excerpt, extracted, load
from scipy.signal import butter, sosfiltfilt

CACHE = CACHES / "audit0345_remeasure.pkl"
WORKERS = 24
VIEWS = (
    "contrast",
    "contrast_early",
    "contrast_middle",
    "contrast_late",
    "contrast_best_frames",
    "contrast_low_teeth",
    "contrast_high_teeth",
    "contrast_first_four_teeth",
    "tone_to_noise",
    "fall_after_60ms",
    "fall_after_120ms",
    "rise_before_60ms",
    "width_3db",
    "width_10db",
    "voiced_share",
    "pitch_wander",
    "peak_snr",
)
SPLIT_HZ = 2000


class SplitComb(PitchTracker):
    """0326's comb, read tooth by tooth along the pitch path it chose."""

    def teeth(self, y, start, stop):
        centres = np.arange(start, stop) * HOP
        half = self.WINDOW // 2
        padded = np.pad(y, (half, half))
        frames = np.stack([padded[c : c + self.WINDOW] for c in centres])
        db = 20 * np.log10(np.abs(np.fft.rfft(frames * self.window, self.NFFT, axis=1)) + 1e-7)
        contrast = np.clip(db[:, self.tooth] - 0.5 * (db[:, self.left] + db[:, self.right]), -20, 30)
        path = self._best_path((contrast * self.weight).sum(2))
        rows = np.arange(len(path))
        along, valid = contrast[rows, path], self.valid[path]
        at = self.CANDIDATES[path][:, None] * np.arange(1, along.shape[1] + 1)
        return self.CANDIDATES[path], along, valid, at

    @staticmethod
    def mean(along, mask):
        seen = mask.sum(1)
        return np.where(seen > 0, (along * mask).sum(1) / np.maximum(seen, 1), np.nan)

    @staticmethod
    def first(valid, count):
        order = np.cumsum(valid, 1)
        return valid & (order <= count)


class ToneToNoise:
    """How periodic a frame is, from its autocorrelation at the pitch the comb found. No comb involved."""

    WINDOW = 480

    def __init__(self):
        self.band = butter(4, [500, 4000], "bandpass", fs=SR, output="sos")

    def of(self, y, start, stop, hz):
        lo, hi = max(0, start * HOP - 2 * self.WINDOW), min(len(y), stop * HOP + 2 * self.WINDOW)
        piece = sosfiltfilt(self.band, y[lo:hi])
        out = []
        for frame, pitch in zip(range(start, stop), hz):
            centre = frame * HOP - lo
            a = centre - self.WINDOW // 2
            best = -1.0
            for lag in self._lags(pitch):
                if a < 0 or a + self.WINDOW + lag > len(piece):
                    continue
                x, z = piece[a : a + self.WINDOW], piece[a + lag : a + lag + self.WINDOW]
                best = max(best, float(x @ z / (np.sqrt((x @ x) * (z @ z)) + 1e-12)))
            out.append(np.nan if best <= 0 else 10 * np.log10(best / max(1 - best, 1e-4)))
        return np.array(out)

    @staticmethod
    def _lags(pitch):
        centre = SR / pitch
        return range(max(2, int(np.floor(centre * 0.94))), int(np.ceil(centre * 1.06)) + 1)


class CallViews:
    """Every view of one call."""

    def __init__(self):
        self.comb, self.tone = SplitComb(), ToneToNoise()

    def of(self, excerpt, call):
        y, db = excerpt.y, excerpt.loudness.db
        hz, along, valid, at = self.comb.teeth(y, call.start, call.stop)
        whole = self.comb.mean(along, valid)
        early, middle, late = np.array_split(np.arange(len(hz)), 3)
        tone = self.tone.of(y, call.start, call.stop, hz)
        semitones = 12 * np.log2(hz)
        above = np.flatnonzero(db[call.start : call.stop] >= db[call.peak] - 3)
        return [
            np.median(whole),
            np.median(whole[early]),
            np.median(whole[middle]),
            np.median(whole[late]),
            np.percentile(whole, 90),
            np.nanmedian(self.comb.mean(along, valid & (at < SPLIT_HZ))),
            np.nanmedian(self.comb.mean(along, valid & (at >= SPLIT_HZ))),
            np.nanmedian(self.comb.mean(along, self.comb.first(valid, 4))),
            np.nanmedian(tone) if np.isfinite(tone).any() else np.nan,
            self._drop(db, call.peak, call.stop - 1 + 6),
            self._drop(db, call.peak, call.stop - 1 + 12),
            self._drop(db, call.peak, call.start - 6),
            np.log2(above[-1] - above[0] + 1),
            np.log2(call.stop - call.start),
            float((whole >= 4).mean()),
            float(np.median(np.abs(np.diff(semitones)))) if len(hz) > 1 else np.nan,
            call.snr,
        ]

    @staticmethod
    def _drop(db, peak, at):
        return float(db[peak] - db[at]) if 0 <= at < len(db) else np.nan


class Worker:
    finder = views = cut = None

    @classmethod
    def start(cls):
        cls.finder, cls.views, cls.cut = CallFinder(), CallViews(), extracted()

    @classmethod
    def one(cls, rid):
        excerpt = Excerpt(load(rid, "calls"), cls.cut[rid]["peaks"], cls.finder)
        if not excerpt.usable:
            return rid, None
        return rid, np.array([cls.views.of(excerpt, c) for c in excerpt.calls])


def per_call():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    ids = [int(i) for i in AuditRows().ids]
    with Pool(WORKERS, initializer=Worker.start) as pool:
        found = dict(pool.imap_unordered(Worker.one, ids, chunksize=20))
    CACHES.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps(found))
    return found


class Remeasured:
    """One row per recording: the middle call's value of every view, in the order of the audit's rows."""

    def __init__(self, rows):
        found = per_call()
        blank = np.full(len(VIEWS), np.nan)
        self.per_call = [found.get(int(i)) for i in rows.ids]
        with np.errstate(all="ignore"):
            self.values = np.stack([blank if v is None else np.nanmedian(v, 0) for v in self.per_call])

    def view(self, name):
        return self.values[:, VIEWS.index(name)]


if __name__ == "__main__":
    rows = AuditRows()
    again = Remeasured(rows)
    mine, theirs = again.view("contrast"), rows.harmonic_raw
    have = np.isfinite(mine)
    print("recordings measured again:", int(have.sum()), "of", len(rows))
    print("largest gap from the stored measure (dB):", float(np.abs(mine[have] - theirs[have]).max()))
