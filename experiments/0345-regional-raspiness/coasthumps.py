"""Added after the audits: is the coast's upper hump of pitch real, or close harmonics read at three times their spacing?

The audit of this experiment found the coast's pitch in two humps. The audit of 0346 found that the meter reads
harmonics under about 300 Hz apart at three times their spacing. Put together: a low voice would be read as a
high one. Every recording is read again call by call with that audit's reader, which gives the spacing the
spectrum itself shows, and the comb's contrast is taken again at that spacing.
"""

import json
import pickle
import sys
from multiprocessing import Pool

import numpy as np
from callmap import ARCHIVES, HARMONIC, HERE, ROOT, CallRecordings  # isort: skip

from tests import Gap, Places

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
sys.path.insert(0, str(ROOT / "experiments" / "0346-fish-crows-in-appalachia" / "audit"))

from audit_core import DATA  # noqa: E402
from audit_fishpitch import CallReader  # noqa: E402
from calls import HOP, SR, PitchTracker  # noqa: E402
from crowgpt.progress import Run  # noqa: E402
from measure import extracted, load  # noqa: E402

KEPT = DATA / "experiments" / "0345-regional-raspiness" / "calls-read-call-by-call.pkl"
WORKERS, CHUNK = 12, 8
WITHIN = 0.12
HUMP_HZ = 740
CLOSE_HZ = 300
PLACES = ("Pacific Northwest coast", "West", "East")


class CombNear(PitchTracker):
    """The comb's best spacing and contrast near a spacing given to it, where the meter searches its whole range."""

    def near(self, y, start, stop, spacing):
        """The spacing within 12% of the one given that the comb scores highest over the call, and that score."""
        near = np.flatnonzero(np.abs(np.log(self.CANDIDATES / spacing)) < WITHIN) if np.isfinite(spacing) else []
        if not len(near):
            return np.nan, np.nan
        centres = np.arange(start, stop) * HOP
        padded = np.pad(y, (self.WINDOW // 2, self.WINDOW // 2))
        frames = np.stack([padded[c : c + self.WINDOW] for c in centres])
        db = 20 * np.log10(np.abs(np.fft.rfft(frames * self.window, self.NFFT, axis=1)) + 1e-7)
        contrast = db[:, self.tooth[near]] - 0.5 * (db[:, self.left[near]] + db[:, self.right[near]])
        score = np.median((np.clip(contrast, -20, 30) * self.weight[near]).sum(2), axis=0)
        return float(self.CANDIDATES[near[score.argmax()]]), float(score.max())


class Reader(CallReader):
    def __init__(self):
        super().__init__()
        self.comb = CombNear()

    def _one(self, y, call, onsets, spectra, yin):
        row = super()._one(y, call, onsets, spectra, yin)
        found = self.comb.near(y, call.start, call.stop, row["spectrum_period_hz"])
        row["comb_near_spectrum_hz"], row["comb_near_spectrum_db"] = found
        return row


class Worker:
    reader = None

    @classmethod
    def start(cls):
        cls.reader = Reader()

    @classmethod
    def hear(cls, job):
        return job["id"], cls.reader.read(load(job["id"], "calls"), job["peaks"])


class ReadAgain:
    """Every recording of the sample, call by call."""

    def __init__(self, ids):
        self.ids = [int(i) for i in ids]

    def calls(self, run):
        if KEPT.exists():
            return pickle.loads(KEPT.read_bytes())
        cut = extracted()
        jobs = [{"id": i, "peaks": cut[i]["peaks"]} for i in self.ids]
        found = {}
        with run.stage("reading calls again") as stage, Pool(WORKERS, initializer=Worker.start) as pool:
            for rid, calls in pool.imap_unordered(Worker.hear, jobs, chunksize=CHUNK):
                found[rid] = calls
                if len(found) % 100 == 0 or len(found) == len(jobs):
                    stage.update(len(found), len(jobs))
        KEPT.parent.mkdir(parents=True, exist_ok=True)
        KEPT.write_bytes(pickle.dumps(found))
        return found


class Reading:
    """How one call's meter reading sits against the spacing its spectrum shows."""

    def __init__(self, call):
        self.meter, self.period = call["meter_any_hz"], call["spectrum_period_hz"]
        self.contrast = call["meter_contrast_db"]
        self.near, self.contrast_near = call["comb_near_spectrum_hz"], call["comb_near_spectrum_db"]
        self.gap = call["median_gap_hz"]

    @property
    def readable(self):
        return bool(np.isfinite(self.period))

    def _near(self, times):
        return self.readable and abs(np.log(self.meter / self.period / times)) < WITHIN

    @property
    def agrees(self):
        return self._near(1)

    @property
    def tripled(self):
        return self._near(3)

    @property
    def doubled(self):
        return self._near(2)

    @property
    def mended(self):
        if self.tripled or self.doubled:
            return self.period
        return self.meter


class Humps:
    def __init__(self, run):
        self.recordings = r = CallRecordings()
        coast = r.region == "Pacific Northwest"
        self.place = {"Pacific Northwest coast": coast, "West": r.side == "West", "East": r.side == "East"}
        self.pairs = Places(r).pairs
        calls = ReadAgain(r.all.ids).calls(run)
        self.calls = [[Reading(c) for c in calls.get(int(i), [])] for i in r.all.ids]
        self.rng = np.random.default_rng(345)

    def same_as_stored(self):
        """The reread contrast of a recording against the stored one, to show the same calls were read."""
        mine = np.array([np.median([c.contrast for c in calls]) if calls else np.nan for calls in self.calls])
        stored = self.recordings.all.raw[:, self._column(HARMONIC)]
        both = np.isfinite(mine) & np.isfinite(stored)
        return {
            "recordings_read": int(np.isfinite(mine).sum()),
            "recordings_stored": int(np.isfinite(stored).sum()),
            "largest_difference_db": round(float(np.abs(mine[both] - stored[both]).max()), 4),
        }

    @staticmethod
    def _column(name):
        from callmap import NAMES

        return NAMES.index(name)

    def by_call(self):
        out = {}
        for name in PLACES:
            for archive in ARCHIVES + ("both",):
                rows = self.place[name] if archive == "both" else self.place[name] & (self.recordings.archive == archive)
                calls = [c for i in np.flatnonzero(rows) for c in self.calls[i]]
                out[f"{name}, {archive}"] = self._calls(calls)
        return out

    @staticmethod
    def _share(calls, test):
        return round(float(np.mean([test(c) for c in calls])), 3) if calls else None

    def _calls(self, calls):
        high = [c for c in calls if c.meter >= HUMP_HZ]
        low = [c for c in calls if c.meter < HUMP_HZ]
        readable = [c for c in calls if c.readable]
        return {
            "calls": len(calls),
            "meter_at_740_hz_or_over": self._share(calls, lambda c: c.meter >= HUMP_HZ),
            "spectrum_shows_no_spacing": self._share(calls, lambda c: not c.readable),
            "meter_agrees_with_the_spectrum": self._share(calls, lambda c: c.agrees),
            "meter_reads_three_times_the_spectrum": self._share(calls, lambda c: c.tripled),
            "meter_reads_twice_the_spectrum": self._share(calls, lambda c: c.doubled),
            "spectrum_spacing_under_300_hz": self._share(readable, lambda c: c.period < CLOSE_HZ),
            "spectrum_spacing_hz_quartiles": [round(float(v)) for v in np.percentile([c.period for c in readable], [25, 50, 75])],
            "of_the_calls_at_740_or_over": {
                "meter_agrees": self._share(high, lambda c: c.agrees),
                "meter_reads_three_times": self._share(high, lambda c: c.tripled),
                "meter_reads_twice": self._share(high, lambda c: c.doubled),
                "no_spacing_shown": self._share(high, lambda c: not c.readable),
                "gap_between_neighbouring_peaks_hz_quartiles": self._quartiles([c.gap for c in high]),
            },
            "of_the_calls_under_740": {
                "meter_agrees": self._share(low, lambda c: c.agrees),
                "meter_reads_three_times": self._share(low, lambda c: c.tripled),
                "gap_between_neighbouring_peaks_hz_quartiles": self._quartiles([c.gap for c in low]),
            },
        }

    @staticmethod
    def _quartiles(values):
        values = np.array(values, float)
        values = values[np.isfinite(values)]
        return [round(float(v)) for v in np.percentile(values, [25, 50, 75])] if len(values) else None

    def per_recording(self, value, keep=lambda c: True, fewest=1):
        out = np.full(len(self.calls), np.nan)
        for i, calls in enumerate(self.calls):
            mine = [value(c) for c in calls if keep(c)]
            mine = [v for v in mine if np.isfinite(v)]
            if len(mine) >= fewest:
                out[i] = np.median(mine)
        return out

    def gaps(self, values):
        r, out = self.recordings, {}
        for name, (here, there) in self.pairs.items():
            out[name] = {}
            for archive in ARCHIVES + ("both",):
                use = np.isfinite(values) & (here | there)
                if archive != "both":
                    use &= r.archive == archive
                out[name][archive] = Gap(r.person[use], values[use], here[use], there[use]).report()
        return out

    def pitch(self):
        semitones = lambda hz: 12 * np.log2(hz / 440)  # noqa: E731
        return {
            "meter, as it reads": self.gaps(self.per_recording(lambda c: semitones(c.meter))),
            "meter, with doubled and tripled calls put at the spectrum's spacing": self.gaps(
                self.per_recording(lambda c: semitones(c.mended))
            ),
            "meter, only calls where it agrees with the spectrum": self.gaps(
                self.per_recording(lambda c: semitones(c.meter), lambda c: c.agrees)
            ),
            "the spectrum's spacing": self.gaps(self.per_recording(lambda c: semitones(c.period))),
            "the comb's best spacing near the spectrum's": self.gaps(self.per_recording(lambda c: semitones(c.near))),
        }

    def contrast(self):
        return {
            "meter, as it reads": self.gaps(self.per_recording(lambda c: c.contrast)),
            "only calls where the meter agrees with the spectrum": self.gaps(
                self.per_recording(lambda c: c.contrast, lambda c: c.agrees)
            ),
            "only calls under 740 Hz where the meter agrees": self.gaps(
                self.per_recording(lambda c: c.contrast, lambda c: c.agrees and c.meter < HUMP_HZ)
            ),
            "the comb's best score near the spectrum's spacing": self.gaps(
                self.per_recording(lambda c: c.contrast_near)
            ),
            "the same, only calls where the meter and the spectrum disagree": self.gaps(
                self.per_recording(lambda c: c.contrast_near, lambda c: not c.agrees)
            ),
        }

    def middle_hz(self):
        out = {}
        for label, value in (
            ("meter", lambda c: c.meter),
            ("mended", lambda c: c.mended),
            ("spectrum", lambda c: c.period),
            ("comb near the spectrum", lambda c: c.near),
        ):
            read = self.per_recording(value)
            out[label] = {name: self._quartiles(read[self.place[name]]) for name in PLACES}
        return out


if __name__ == "__main__":
    run = Run("0345 the coast's two humps", ["reading calls again", "comparing"])
    study = Humps(run)
    with run.stage("comparing"):
        found = {
            "same_calls_as_stored": study.same_as_stored(),
            "calls": study.by_call(),
            "recording_spacing_hz_quartiles": study.middle_hz(),
            "pitch_semitones": study.pitch(),
            "harmonic_contrast_db": study.contrast(),
        }
    (HERE / "coasthumps.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
