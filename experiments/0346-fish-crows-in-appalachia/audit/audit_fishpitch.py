"""Part B of the audit: is the low pitch of calls filed as Fish Crow real, or the meter's mistake?

The same calls the experiment measured are found again (0326's cutter, this file's own choice of windows), then
each call's harmonic spacing is estimated three ways that share nothing with 0326's comb: the periodicity of the
log spectrum, YIN on the band-passed wave, and the spacing between the spectral peaks themselves.
"""

import json
import os
import pickle
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np
from audit_core import AUDIT, DATA, ROOT, database

sys.path.insert(0, str(ROOT / "experiments" / "0331-regional-voices"))

from hexvoices import EAST, region  # noqa: E402  isort: skip

import librosa  # noqa: E402
from calls import FPS, HOP, SR, CallFinder, CallMeter, Loudness  # noqa: E402
from extract import EXCERPT, MIN_SECONDS, Excerpter, decode  # noqa: E402
from measure import Excerpt, extracted, load  # noqa: E402
from scipy.signal import butter, find_peaks, sosfiltfilt  # noqa: E402

FISH, AMERICAN = "Fish Crow", "American Crow"
SURE, RIVAL = 0.5, 0.1
WORKERS = 10
DRAWS = 4000


def semitones(hz):
    return 12 * np.log2(np.asarray(hz, float) / 440)


def hertz(st):
    return float(440 * 2 ** (st / 12))


class Spectra:
    """Log spectra of 40 ms frames centred on 10 ms steps, finer than the meter's."""

    WINDOW, NFFT = 640, 8192

    def __init__(self, y):
        self.padded = np.pad(y, (self.WINDOW // 2, self.WINDOW // 2))
        self.taper = np.hanning(self.WINDOW)
        self.hz = np.arange(self.NFFT // 2 + 1) * SR / self.NFFT

    def db(self, frames):
        cut = np.stack([self.padded[f * HOP : f * HOP + self.WINDOW] for f in frames]) * self.taper
        return 20 * np.log10(np.abs(np.fft.rfft(cut, self.NFFT, axis=1)) + 1e-7)


class SpacingBySpectrumPeriod:
    """How far apart the ripples of the log spectrum are between 500 and 4000 Hz: a cepstrum on that band."""

    BAND = (500, 4000)
    RANGE = (150, 1000)
    PAD = 16
    NEAR = 0.6

    def of(self, spectra, frames):
        keep = (spectra.hz >= self.BAND[0]) & (spectra.hz <= self.BAND[1])
        band = spectra.db(frames)[:, keep]
        x = np.arange(band.shape[1])
        band = band - np.stack([np.polyval(np.polyfit(x, row, 2), x) for row in band])
        size = self.PAD * band.shape[1]
        ripple = np.abs(np.fft.rfft(band * np.hanning(band.shape[1]), size, axis=1)).mean(0)
        step = SR / Spectra.NFFT
        with np.errstate(divide="ignore"):
            period = size * step / np.arange(len(ripple))
        inside = (period >= self.RANGE[0]) & (period <= self.RANGE[1])
        peaks, _ = find_peaks(np.where(inside, ripple, 0))
        peaks = peaks[inside[peaks]]
        if not len(peaks):
            return np.nan, np.nan, np.nan
        strongest = peaks[ripple[peaks].argmax()]
        near = peaks[ripple[peaks] >= self.NEAR * ripple[strongest]]
        widest = near[period[near].argmax()]
        floor = np.median(ripple[inside])
        return float(period[strongest]), float(period[widest]), float(ripple[strongest] / floor)


class PeriodByYin:
    """YIN on the wave with everything under 400 Hz removed, so wind and traffic cannot set the period."""

    LOW, HIGH = 150, 1000
    FRAME = 1024

    def __init__(self, y):
        clean = sosfiltfilt(butter(4, [400, 4000], "bandpass", fs=SR, output="sos"), y)
        self.track = librosa.yin(
            clean, fmin=self.LOW, fmax=self.HIGH, sr=SR, frame_length=self.FRAME, hop_length=HOP, trough_threshold=0.15
        )

    def of(self, frames):
        frames = [f for f in frames if f < len(self.track)]
        return float(np.median(self.track[frames])) if frames else np.nan


class Partials:
    """The peaks of a call's average spectrum: where they are, how far apart, and where the weight sits."""

    BAND = (250, 4500)
    WITHIN_DB = 25
    PROMINENCE = 6

    def of(self, spectra, frames):
        mean = spectra.db(frames).mean(0)
        keep = (spectra.hz >= self.BAND[0]) & (spectra.hz <= self.BAND[1])
        hz, level = spectra.hz[keep], mean[keep]
        peaks, _ = find_peaks(level, prominence=self.PROMINENCE, distance=int(80 / (SR / Spectra.NFFT)))
        peaks = peaks[level[peaks] >= level.max() - self.WITHIN_DB]
        power = 10 ** (level / 10)
        gaps = np.diff(hz[peaks])
        return {
            "peaks_hz": [round(float(v)) for v in hz[peaks]],
            "median_gap_hz": float(np.median(gaps)) if len(gaps) else np.nan,
            "loudest_hz": float(hz[level.argmax()]),
            "centroid_hz": float((hz * power).sum() / power.sum()),
            "lowest_peak_hz": float(hz[peaks[0]]) if len(peaks) else np.nan,
        }

    @staticmethod
    def alternation(spectra, frames, spacing):
        """Mean level at even multiples of a spacing minus odd multiples, 500 to 4000 Hz: above zero means half of it is a subharmonic."""
        mean = spectra.db(frames).mean(0)
        k = np.arange(1, int(4000 / spacing) + 1)
        k = k[k * spacing >= 500]
        level = mean[np.round(k * spacing / (SR / Spectra.NFFT)).astype(int)]
        even, odd = level[k % 2 == 0], level[k % 2 == 1]
        return float(even.mean() - odd.mean()) if len(even) and len(odd) else np.nan


class CallReader:
    """Every wanted call of one excerpt, by the meter and by the three independent estimates."""

    def __init__(self):
        self.finder, self.meter = CallFinder(), CallMeter()
        self.period, self.partials = SpacingBySpectrumPeriod(), Partials()

    def read(self, y, peaks):
        excerpt = Excerpt(y, peaks, self.finder)
        if not excerpt.usable:
            return []
        spectra, yin = Spectra(y), PeriodByYin(y)
        onsets = np.array([c.start for c in excerpt.calls])
        return [self._one(y, c, onsets, spectra, yin) for c in excerpt.calls]

    def _one(self, y, call, onsets, spectra, yin):
        measures = self.meter.measure(y, call, onsets)
        hz, contrast = self.meter.tracker.track(y, call.start, call.stop)
        voiced = contrast >= CallMeter.VOICED
        frames = np.arange(call.start, call.stop)
        frames = frames[voiced] if voiced.sum() >= 2 else frames
        strongest, widest, strength = self.period.of(spectra, frames)
        shape = self.partials.of(spectra, frames)
        meter_hz = hertz(measures[2]) if np.isfinite(measures[2]) else np.nan
        return {
            "frames": int(call.stop - call.start),
            "snr": round(call.snr, 1),
            "voiced_share": round(float(voiced.mean()), 2),
            "meter_hz": meter_hz,
            "meter_any_hz": float(np.median(hz)),
            "meter_contrast_db": float(np.median(contrast)),
            "duration_log2_frames": float(measures[0]),
            "spectrum_period_hz": strongest,
            "spectrum_period_widest_hz": widest,
            "spectrum_period_strength": strength,
            "yin_hz": yin.of(list(frames)),
            "alternation_db_at_meter": self.partials.alternation(spectra, frames, float(np.median(hz))),
        } | shape


class FiledAsFishCrow:
    """The recordings filed as Fish Crow, BirdNET's regions for each, and the calls the experiment took."""

    REGIONS = AUDIT / "audit_regions_without_stored_detections.json"

    def __init__(self):
        db = database()
        self.files = db.execute(
            """select id, file_path, recordist, substr(date, 1, 4), analyzed_at is not null, source = 'xeno_canto'
               from recordings where slug = 'fish-crow' and downloaded = 1 order by id"""
        ).fetchall()
        self.regions = defaultdict(list)
        query = """select d.recording_id, d.start_seconds, d.end_seconds, d.species, d.confidence
                   from detections d join recordings r on r.id = d.recording_id where r.slug = 'fish-crow'"""
        for rid, a, b, species, confidence in db.execute(query):
            self.regions[rid].append((a, b, species, confidence))
        db.close()
        self._listen_to_the_rest()

    def _listen_to_the_rest(self):
        if not self.REGIONS.exists():
            sys.path.insert(0, str(ROOT / "analyzer"))
            import birdnet

            found = {
                str(rid): [(c["start"], c["end"], c["species"], c["crow_conf"]) for c in birdnet.analyze(path)]
                for rid, path, _, _, heard, _ in self.files
                if not heard
            }
            self.REGIONS.write_text(json.dumps(found, indent=1) + "\n")
        for rid, regions in json.loads(self.REGIONS.read_text()).items():
            self.regions[int(rid)] = [tuple(r) for r in regions]

    def jobs(self):
        return [
            {"id": rid, "path": path, "regions": self.regions[rid], "xeno_canto": bool(xc), "year": year}
            for rid, path, _, year, _, xc in self.files
        ]


class FishWorker:
    reader = None

    @classmethod
    def start(cls):
        cls.reader = CallReader()

    @staticmethod
    def spans(regions, species, floor):
        rivals = {(a, b) for a, b, s, c in regions if s != species and c >= RIVAL}
        return [(a, b) for a, b, s, c in regions if s == species and c >= floor and (a, b) not in rivals]

    @classmethod
    def hear(cls, job):
        out = {"id": job["id"], "xeno_canto": job["xeno_canto"], "year": job["year"]}
        y = decode(job["path"])
        if len(y) < MIN_SECONDS * SR or not np.isfinite(y).all():
            return out | {"refused": "too short"}
        loudness = Loudness(y)
        calls = cls.reader.finder.find(loudness)
        bed, _ = Excerpter._bed(y, loudness, calls)
        out |= {"refused": None if bed is not None else "no quiet gaps", "events": len(calls)}
        out["isolated_events"] = sum(c.isolated for c in calls)
        windows = {
            FISH: cls.spans(job["regions"], FISH, SURE),
            AMERICAN: cls.spans(job["regions"], AMERICAN, SURE),
            "American Crow at 0.1 or more": cls.spans(job["regions"], AMERICAN, RIVAL),
        }
        for name, spans in windows.items():
            mine = [c for c in calls if c.isolated and Excerpter._named(c, spans)]
            out[name] = None
            if not mine or bed is None:
                continue
            start = Excerpter._best_window(mine, len(loudness.db))
            kept = [c for c in mine if start <= c.start and c.stop <= start + EXCERPT]
            found = cls.reader.read(y[start * HOP : (start + EXCERPT) * HOP], [c.peak - start for c in kept])
            out[name] = {"isolated_in_windows": len(mine), "calls": found} if found else None
        return out


class AmericanWorker:
    reader = None

    @classmethod
    def start(cls):
        cls.reader = CallReader()

    @classmethod
    def hear(cls, job):
        return {"id": job["id"], "calls": cls.reader.read(load(job["id"], "calls"), job["peaks"])}


class EasternAmericanCrows:
    """Xeno-canto people found in no other archive, east of the plains: 0331's list, 0326's clips."""

    def __init__(self):
        from outside import Outsiders

        outsiders, cut = Outsiders(), extracted()
        east = [r for r, a, b in zip(outsiders.rows, outsiders.lat, outsiders.lng) if region(a, b) in EAST]
        self.person = {r.id: r.person for r in east}
        self.jobs = [{"id": r.id, "peaks": cut[r.id]["peaks"]} for r in east]


class SampleAmericanCrows:
    """A seeded draw of the sample's own recordings from the patch and around it, for the meter's failure rate there."""

    EACH = 200

    def __init__(self):
        from audit_core import AuditSample

        sample, cut = AuditSample(), extracted()
        rng = np.random.default_rng(346)
        self.jobs, self.side = [], {}
        for name, mask in (("patch", sample.patch), ("around", sample.around)):
            for i in rng.choice(np.flatnonzero(mask), self.EACH, replace=False):
                rid = int(sample.ids[i])
                self.jobs.append({"id": rid, "peaks": cut[rid]["peaks"]})
                self.side[rid] = name
        self.person = {int(i): p for i, p in zip(sample.ids, sample.person)}


class Summary:
    """Calls to recordings by the median, recordings to people by the mean of semitones, as the experiment did."""

    ESTIMATES = ("meter_hz", "spectrum_period_hz", "spectrum_period_widest_hz", "yin_hz", "median_gap_hz")
    SHAPES = ("loudest_hz", "centroid_hz", "lowest_peak_hz")

    @classmethod
    def recording(cls, calls):
        out = {"calls": len(calls)}
        for key in cls.ESTIMATES + cls.SHAPES:
            values = semitones([c[key] for c in calls])
            out[key] = float(np.nanmedian(values)) if np.isfinite(values).any() else np.nan
        out["alternation_db_at_meter"] = float(np.nanmedian([c["alternation_db_at_meter"] for c in calls]))
        return out

    @classmethod
    def people(cls, recordings, person):
        """recordings: id -> recording summary. Returns key -> array of one value per person."""
        by_person = defaultdict(list)
        for rid, found in recordings.items():
            by_person[person[rid]].append(found)
        out = {}
        for key in cls.ESTIMATES + cls.SHAPES:
            values = [np.nanmean([f[key] for f in found]) if np.isfinite([f[key] for f in found]).any() else np.nan for found in by_person.values()]
            out[key] = np.array(values)
        return out

    @staticmethod
    def gap(a, b, rng):
        a, b = a[np.isfinite(a)], b[np.isfinite(b)]
        draws = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(DRAWS)]
        low, high = np.percentile(draws, [2.5, 97.5])
        return {
            "people": [len(a), len(b)],
            "fish_crow_hz_mean_median": [round(hertz(a.mean())), round(hertz(np.median(a)))],
            "american_crow_hz_mean_median": [round(hertz(b.mean())), round(hertz(np.median(b)))],
            "gap_semitones": [round(float(v), 2) for v in (a.mean() - b.mean(), low, high)],
        }


class Agreement:
    """Call by call: the meter's reading over an independent one, sorted into the ratios a comb can slip to."""

    RATIOS = {"same": 1.0, "meter reads 3 times": 3.0, "meter reads 2 times": 2.0, "meter reads half": 0.5, "meter reads 1.5 times": 1.5}
    WITHIN = 0.12

    @classmethod
    def table(cls, calls, other):
        tally = Counter()
        for c in calls:
            if not (np.isfinite(c["meter_hz"]) and np.isfinite(c[other])):
                tally["no reading"] += 1
                continue
            ratio = c["meter_hz"] / c[other]
            name = next((n for n, r in cls.RATIOS.items() if abs(np.log(ratio / r)) < cls.WITHIN), "other")
            tally[name] += 1
        total = sum(tally.values())
        return {name: [count, round(count / max(1, total), 3)] for name, count in tally.most_common()}


class Bands:
    """Share of call readings in bands of the meter's range, to show whether a species reads in one lump or two."""

    EDGES = (260, 300, 350, 400, 450, 520, 600, 680, 760, 860, 951)

    @classmethod
    def of(cls, hz):
        hz = np.asarray(hz, float)
        hz = hz[np.isfinite(hz)]
        count, _ = np.histogram(hz, cls.EDGES)
        return {f"{a}-{b}": round(float(n / max(1, len(hz))), 3) for a, b, n in zip(cls.EDGES, cls.EDGES[1:], count)}


class Study:
    def __init__(self):
        self.filed = FiledAsFishCrow()
        self.cache = {r["id"]: r for r in pickle.loads((DATA / "experiments" / "0346-fish-crows-in-appalachia" / "filed-as-fish-crow.pkl").read_bytes())}
        self.rng = np.random.default_rng(20261218)

    def run(self):
        eastern, sample = EasternAmericanCrows(), SampleAmericanCrows()
        heard = self.heard(eastern, sample)
        return self.report(heard["filed_as_fish_crow"], heard["eastern_american_crows"], eastern, heard["sample_draw"], sample)

    def heard(self, eastern=None, sample=None):
        """Every call read once; kept between runs in the file AUDIT_CALLS names, when it names one."""
        kept = os.environ.get("AUDIT_CALLS")
        if kept and os.path.exists(kept):
            with open(kept, "rb") as source:
                return pickle.load(source)
        found = self._hear(eastern or EasternAmericanCrows(), sample or SampleAmericanCrows())
        if kept:
            with open(kept, "wb") as target:
                pickle.dump(found, target)
        return found

    def _hear(self, eastern, sample):
        with Pool(WORKERS, initializer=FishWorker.start) as pool:
            fish = pool.map(FishWorker.hear, self.filed.jobs(), chunksize=2)
        with Pool(WORKERS, initializer=AmericanWorker.start) as pool:
            american = pool.map(AmericanWorker.hear, eastern.jobs, chunksize=2)
            drawn = pool.map(AmericanWorker.hear, sample.jobs, chunksize=4)
        return {"filed_as_fish_crow": fish, "eastern_american_crows": american, "sample_draw": drawn}

    def report(self, fish, american, eastern, drawn, sample):
        fish_person = {rid: row["person"] for rid, row in self.cache.items()}
        fish_recordings = {r["id"]: Summary.recording(r[FISH]["calls"]) for r in fish if r.get(FISH)}
        american_recordings = {r["id"]: Summary.recording(r["calls"]) for r in american if r["calls"]}
        fish_calls = [c for r in fish if r.get(FISH) for c in r[FISH]["calls"]]
        american_calls = [c for r in american for c in r["calls"]]
        fish_people = Summary.people(fish_recordings, fish_person)
        american_people = Summary.people(american_recordings, eastern.person)
        out = {"same_calls_as_the_experiment": self._same(fish_recordings)}
        out["calls"] = {
            "fish_crow": {"recordings": len(fish_recordings), "calls": len(fish_calls), "per_recording": self._spread([f["calls"] for f in fish_recordings.values()])},
            "american_crow_xeno_canto_east": {"recordings": len(american_recordings), "calls": len(american_calls), "per_recording": self._spread([f["calls"] for f in american_recordings.values()])},
            "fish_crow_recordings_by_events": self._events(fish),
        }
        out["fish_minus_american_by_estimate"] = {
            key: Summary.gap(fish_people[key], american_people[key], self.rng) for key in Summary.ESTIMATES + Summary.SHAPES
        }
        out["meter_against_independent_call_by_call"] = {
            species: {other: Agreement.table(calls, other) for other in ("spectrum_period_hz", "spectrum_period_widest_hz", "yin_hz")}
            for species, calls in ((FISH, fish_calls), (AMERICAN, american_calls))
        }
        out["where_the_readings_fall"] = {
            species: {key: Bands.of([c[key] for c in calls]) for key in ("meter_hz", "spectrum_period_hz", "yin_hz")}
            for species, calls in ((FISH, fish_calls), (AMERICAN, american_calls))
        }
        out["recording_medians_hz"] = {
            species: {
                key: sorted(round(hertz(f[key])) for f in found.values() if np.isfinite(f[key]))
                for key in ("meter_hz", "spectrum_period_hz", "yin_hz")
            }
            for species, found in ((FISH, fish_recordings), (AMERICAN, american_recordings))
        }
        out["subharmonics"] = {
            species: self._spread([c["alternation_db_at_meter"] for c in calls if np.isfinite(c["alternation_db_at_meter"])])
            for species, calls in ((FISH, fish_calls), (AMERICAN, american_calls))
        }
        settled = [
            c["alternation_db_at_meter"]
            for c in fish_calls
            if np.isfinite(c["meter_hz"]) and c["meter_hz"] < 450 and abs(np.log(c["meter_hz"] / c["spectrum_period_hz"])) < Agreement.WITHIN
        ]
        out["subharmonics"]["fish_crow_calls_read_under_450_with_the_spectrum_agreeing"] = self._spread(settled) | {
            "share_with_even_multiples_6_db_over_odd": round(float(np.mean(np.array(settled) > 6)), 3)
        }
        out["high_reading_fish_crow_recordings"] = self._high(fish_recordings, fish)
        out["fish_crow_people_above_the_american_median"] = self._above(fish_recordings, fish_person, american_people)
        out["american_crow_windows_in_fish_crow_recordings"] = self._leaks(fish)
        out["without_the_planned_reading_of_other_sources"] = self._xeno_canto_only(fish, fish_recordings, fish_person, american_people)
        out["sample_draw"] = self._drawn(drawn, sample)
        out["two_lumps"] = self._lumps(fish_recordings, fish_person, fish_calls, american_people)
        out["comparison_group"] = self._comparison(american_people)
        out["meter_by_the_spacing_the_spectrum_shows"] = self._by_spacing(fish_calls)
        out["events_that_may_not_be_crow_calls"] = {
            FISH: self._other_sounds([r[FISH]["calls"] for r in fish if r.get(FISH)]),
            AMERICAN: self._other_sounds([r["calls"] for r in american if r["calls"]]),
        }
        return out

    def _same(self, fish_recordings):
        gaps, missing = [], 0
        for rid, row in self.cache.items():
            cached = row.get(FISH)
            mine = fish_recordings.get(rid)
            if (cached is None) != (mine is None):
                missing += 1
            elif cached is not None:
                gaps.append(abs(cached["measures"][2] - mine["meter_hz"]))
        return {"recordings_compared": len(gaps), "largest_difference_semitones": round(float(np.nanmax(gaps)), 4), "measured_in_one_but_not_the_other": missing}

    @staticmethod
    def _spread(values):
        values = np.asarray(values, float)
        return {"n": len(values)} | {f"p{q}": round(float(np.percentile(values, q)), 2) for q in (10, 25, 50, 75, 90)}

    @staticmethod
    def _events(fish):
        rows = [r for r in fish if r.get(FISH)]
        return {
            "events_per_recording": Study._spread([r["events"] for r in rows]),
            "isolated_per_recording": Study._spread([r["isolated_events"] for r in rows]),
            "isolated_in_fish_crow_windows": Study._spread([r[FISH]["isolated_in_windows"] for r in rows]),
            "measured_calls_with_no_pitch": int(sum(not np.isfinite(c["meter_hz"]) for r in rows for c in r[FISH]["calls"])),
            "measured_calls": int(sum(len(r[FISH]["calls"]) for r in rows)),
            "recordings_with_one_call": sum(len(r[FISH]["calls"]) == 1 for r in rows),
        }

    @staticmethod
    def _high(fish_recordings, fish):
        """Fish Crow recordings the meter reads at 600 Hz or more: what the independent estimates say of the same calls."""
        calls = {r["id"]: r[FISH]["calls"] for r in fish if r.get(FISH)}
        rows = []
        for rid, found in fish_recordings.items():
            if hertz(found["meter_hz"]) < 600:
                continue
            rows.append(
                {
                    "id": rid,
                    "calls": found["calls"],
                    "meter_hz": round(hertz(found["meter_hz"])),
                    "spectrum_period_hz": round(hertz(found["spectrum_period_hz"])),
                    "yin_hz": round(hertz(found["yin_hz"])),
                    "median_gap_hz": round(hertz(found["median_gap_hz"])) if np.isfinite(found["median_gap_hz"]) else None,
                    "meter_per_call": [round(c["meter_hz"]) if np.isfinite(c["meter_hz"]) else None for c in calls[rid]],
                    "spectrum_period_per_call": [round(c["spectrum_period_hz"]) if np.isfinite(c["spectrum_period_hz"]) else None for c in calls[rid]],
                }
            )
        third = sum(abs(np.log(r["meter_hz"] / r["spectrum_period_hz"] / 3)) < 0.12 for r in rows)
        same = sum(abs(np.log(r["meter_hz"] / r["spectrum_period_hz"])) < 0.12 for r in rows)
        return {"recordings": len(rows), "meter_is_3_times_the_spectrum_period": third, "meter_agrees_with_the_spectrum_period": same, "rows": rows}

    @staticmethod
    def _above(fish_recordings, fish_person, american_people):
        middle = np.nanmedian(american_people["meter_hz"])
        by_person = defaultdict(list)
        for rid, found in fish_recordings.items():
            by_person[fish_person[rid]].append((rid, found))
        rows = []
        for n, (person, found) in enumerate(sorted(by_person.items())):
            mean = np.nanmean([f["meter_hz"] for _, f in found])
            if mean > middle:
                rows.append(
                    {
                        "person": f"person {n}",
                        "recordings": len(found),
                        "meter_hz": round(hertz(mean)),
                        "meter_by_recording": [round(hertz(f["meter_hz"])) for _, f in found],
                        "spectrum_period_by_recording": [round(hertz(f["spectrum_period_hz"])) for _, f in found],
                        "yin_by_recording": [round(hertz(f["yin_hz"])) for _, f in found],
                        "calls_by_recording": [f["calls"] for _, f in found],
                    }
                )
        return {"american_middle_hz": round(hertz(middle)), "people": rows}

    def _leaks(self, fish):
        out = {}
        for name in (AMERICAN, "American Crow at 0.1 or more"):
            rows = []
            for r in fish:
                if not r.get(name):
                    continue
                found = Summary.recording(r[name]["calls"])
                cached = self.cache[r["id"]]
                rows.append(
                    {
                        "id": r["id"],
                        "xeno_canto": r["xeno_canto"],
                        "best_fish_crow": cached["fish_crow"],
                        "best_american_crow": cached["american_crow"],
                        "would_pass_the_filter": bool(cached["american_crow"] >= 0.5 and cached["fish_crow"] < 0.25),
                        "calls": found["calls"],
                        "meter_hz": round(hertz(found["meter_hz"])) if np.isfinite(found["meter_hz"]) else None,
                        "spectrum_period_hz": round(hertz(found["spectrum_period_hz"])),
                        "yin_hz": round(hertz(found["yin_hz"])),
                        "meter_per_call": [round(c["meter_hz"]) if np.isfinite(c["meter_hz"]) else None for c in r[name]["calls"]],
                    }
                )
            out[name] = rows
        return out

    @staticmethod
    def _lumps(fish_recordings, fish_person, fish_calls, american_people):
        """The meter's readings of recordings filed as Fish Crow, either side of 600 Hz."""
        hz = {rid: hertz(f["meter_hz"]) for rid, f in fish_recordings.items()}
        low = [v for v in hz.values() if v < 600]
        high = [v for v in hz.values() if v >= 600]
        middle = hertz(np.nanmedian(american_people["meter_hz"]))
        period = np.array([c["spectrum_period_hz"] for c in fish_calls])
        read = period[period < 950]
        return {
            "recordings_under_600": {"n": len(low), "median_hz": round(float(np.median(low))), "semitones_from_american_middle": round(float(12 * np.log2(np.median(low) / middle)), 1)},
            "recordings_at_600_or_more": {"n": len(high), "median_hz": round(float(np.median(high))), "semitones_from_american_middle": round(float(12 * np.log2(np.median(high) / middle)), 1)},
            "recordings_above_the_american_middle": sum(v > middle for v in hz.values()),
            "people": len({fish_person[rid] for rid in hz}),
            "people_with_a_recording_at_600_or_more": len({fish_person[rid] for rid, v in hz.items() if v >= 600}),
            "people_with_recordings_on_both_sides": len({fish_person[rid] for rid, v in hz.items() if v >= 600} & {fish_person[rid] for rid, v in hz.items() if v < 600}),
            "calls_whose_spectrum_period_could_be_read": int(len(read)),
            "of_those_under_300_hz": round(float(np.mean(read < 300)), 3),
            "of_those_under_450_hz": round(float(np.mean(read < 450)), 3),
            "spectrum_period_of_those_hz_quartiles": [round(float(v)) for v in np.percentile(read, [25, 50, 75])],
        }

    @staticmethod
    def _by_spacing(fish_calls):
        """Fish Crow calls sorted by the spacing the spectrum shows: how often the meter agrees, and how often it reads three times it."""
        meter = np.array([c["meter_hz"] for c in fish_calls])
        period = np.array([c["spectrum_period_hz"] for c in fish_calls])
        out = {}
        for low, high in ((150, 260), (260, 300), (300, 330), (330, 450), (450, 950)):
            mine = (period >= low) & (period < high)
            ratio = np.log(meter[mine] / period[mine])
            out[f"{low}-{high}"] = {
                "calls": int(mine.sum()),
                "meter_agrees": round(float(np.mean(np.abs(ratio) < Agreement.WITHIN)), 2),
                "meter_reads_3_times": round(float(np.mean(np.abs(ratio - np.log(3)) < Agreement.WITHIN)), 2),
            }
        lost = period >= 950
        out["no ripple found"] = {"calls": int(lost.sum()), "meter_at_600_or_more": round(float(np.mean(meter[lost] >= 600)), 2)}
        return out

    @staticmethod
    def _other_sounds(recordings):
        """Events whose loudest partial is outside 800 to 2,200 Hz, where neither crow's call puts it."""
        outside = lambda c: c["loudest_hz"] < 800 or c["loudest_hz"] > 2200  # noqa: E731
        calls = [c for r in recordings for c in r]
        return {
            "calls": len(calls),
            "loudest_partial_outside": int(sum(outside(c) for c in calls)),
            "recordings": len(recordings),
            "recordings_where_most_are_outside": int(sum(np.mean([outside(c) for c in r]) >= 0.5 for r in recordings)),
            "loudest_partial_hz_quartiles": [round(float(v)) for v in np.percentile([c["loudest_hz"] for c in calls], [25, 50, 75])],
        }

    @staticmethod
    def _comparison(american_people):
        """Xeno-canto's eastern people against the sample's own eastern people, pitch as measured."""
        from audit_core import AuditSample

        sample = AuditSample()
        east = np.array([region(a, b) in EAST for a, b in zip(sample.lat, sample.lng)])
        by_person = defaultdict(list)
        for person, value in zip(sample.person[east], sample.raw_pitch[east]):
            by_person[person].append(value)
        mine = np.array([np.mean(v) for v in by_person.values()])
        theirs = american_people["meter_hz"]
        return {
            "xeno_canto_east_people": int(np.isfinite(theirs).sum()),
            "xeno_canto_east_hz_10th_50th_90th": [round(hertz(v)) for v in np.nanpercentile(theirs, [10, 50, 90])],
            "sample_east_people": len(mine),
            "sample_east_hz_10th_50th_90th": [round(hertz(v)) for v in np.percentile(mine, [10, 50, 90])],
        }

    def _xeno_canto_only(self, fish, fish_recordings, fish_person, american_people):
        mine = {r["id"] for r in fish if r["xeno_canto"]}
        people = Summary.people({i: f for i, f in fish_recordings.items() if i in mine}, fish_person)
        return {key: Summary.gap(people[key], american_people[key], self.rng) for key in ("meter_hz", "spectrum_period_hz", "yin_hz")}

    def _drawn(self, drawn, sample):
        out = {}
        for side in ("patch", "around"):
            rows = [r for r in drawn if sample.side[r["id"]] == side and r["calls"]]
            calls = [c for r in rows for c in r["calls"]]
            recordings = {r["id"]: Summary.recording(r["calls"]) for r in rows}
            out[side] = {
                "recordings": len(rows),
                "calls": len(calls),
                "meter_against_spectrum_period": Agreement.table(calls, "spectrum_period_hz"),
                "meter_against_yin": Agreement.table(calls, "yin_hz"),
                "recording_median_hz": {
                    key: round(hertz(np.nanmedian([f[key] for f in recordings.values()]))) for key in ("meter_hz", "spectrum_period_hz", "yin_hz")
                },
                "recording_mean_semitones": {
                    key: round(float(np.nanmean([f[key] for f in recordings.values()])), 2) for key in ("meter_hz", "spectrum_period_hz", "yin_hz")
                },
                "meter_bands": Bands.of([c["meter_hz"] for c in calls]),
                "share_of_recordings_meter_under_450": round(float(np.mean([hertz(f["meter_hz"]) < 450 for f in recordings.values() if np.isfinite(f["meter_hz"])])), 3),
            }
        return out


def plain(value):
    return value.item() if isinstance(value, np.generic) else str(value)


if __name__ == "__main__":
    found = Study().run()
    (AUDIT / "audit_fishpitch.json").write_text(json.dumps(found, indent=1, default=plain) + "\n")
    print(json.dumps(found, indent=1, default=plain))
