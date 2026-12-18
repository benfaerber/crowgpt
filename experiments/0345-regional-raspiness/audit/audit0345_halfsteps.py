"""Part B: is the roughness hiss between the harmonics, or a second set of peaks halfway between them?

A peak halfway between harmonics means the voice repeats every two periods. The comb then reports twice the
true pitch and reads the in-between peaks as filled gaps.
"""

import json
import pickle
from multiprocessing import Pool

import numpy as np
from audit0345_data import ARCHIVES, CACHES, HERE, AuditRows, by_archive, show
from calls import HOP, SR, CallFinder, PitchTracker
from measure import Excerpt, extracted, load

CACHE = CACHES / "audit0345_halfsteps.pkl"
WORKERS = 24
HIGH_HZ = 723
HUMP_LOW_HZ, HUMP_HIGH_HZ = 580, 740


class HalfSteps(PitchTracker):
    """Along the comb's own pitch path: the level halfway between teeth against the quarter points either side."""

    def of(self, y, start, stop):
        centres = np.arange(start, stop) * HOP
        half = self.WINDOW // 2
        padded = np.pad(y, (half, half))
        frames = np.stack([padded[c : c + self.WINDOW] for c in centres])
        db = 20 * np.log10(np.abs(np.fft.rfft(frames * self.window, self.NFFT, axis=1)) + 1e-7)
        contrast = np.clip(db[:, self.tooth] - 0.5 * (db[:, self.left] + db[:, self.right]), -20, 30)
        path = self._best_path((contrast * self.weight).sum(2))
        hz = self.CANDIDATES[path]
        teeth = hz[:, None] * np.arange(1, self.tooth.shape[1] + 1)
        inside = (teeth >= self.LOW) & (teeth + hz[:, None] <= self.HIGH)
        rows = np.arange(len(hz))[:, None]

        def level(offset):
            return db[rows, self._bins(teeth + offset * hz[:, None])]

        bump = level(0.5) - 0.5 * (level(0.25) + level(0.75))
        seen = inside.sum(1)
        per_frame = np.where(seen > 0, (bump * inside).sum(1) / np.maximum(seen, 1), np.nan)
        return float(np.nanmedian(per_frame)), float(np.median(hz))


class Worker:
    finder = meter = cut = None

    @classmethod
    def start(cls):
        cls.finder, cls.meter, cls.cut = CallFinder(), HalfSteps(), extracted()

    @classmethod
    def one(cls, rid):
        excerpt = Excerpt(load(rid, "calls"), cls.cut[rid]["peaks"], cls.finder)
        return rid, np.array([cls.meter.of(excerpt.y, c.start, c.stop) for c in excerpt.calls])


def per_call():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    ids = [int(i) for i in AuditRows().ids]
    with Pool(WORKERS, initializer=Worker.start) as pool:
        found = dict(pool.imap_unordered(Worker.one, ids, chunksize=20))
    CACHES.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps(found))
    return found


class HalfStepStudy:
    BUMP_DB = 3.0

    def __init__(self):
        self.rows = rows = AuditRows()
        found = per_call()
        self.calls = [found[int(i)] for i in rows.ids]
        self.bump = np.array([np.nanmedian(c[:, 0]) for c in self.calls])
        self.share = np.array([float((c[:, 0] >= self.BUMP_DB).mean()) for c in self.calls])
        self.pitch_hz = 440 * 2 ** (rows.measure("pitch", raw=True) / 12)

    def by_place(self):
        r, out = self.rows, {}
        for name, mask in (("East", r.east), ("West", r.west), ("coast", r.coast)):
            calls = np.vstack([c for c, m in zip(self.calls, mask) if m])
            high = calls[:, 1] >= HIGH_HZ
            out[name] = {
                "calls": int(len(calls)),
                "median_bump_db": round(float(np.nanmedian(calls[:, 0])), 2),
                "share_of_calls_with_a_bump": round(float((calls[:, 0] >= self.BUMP_DB).mean()), 3),
                "share_of_calls_tracked_high": round(float(high.mean()), 3),
                "share_with_a_bump_among_calls_tracked_high": round(float((calls[high, 0] >= self.BUMP_DB).mean()), 3),
                "share_with_a_bump_among_the_rest": round(float((calls[~high, 0] >= self.BUMP_DB).mean()), 3),
            }
        return out

    def contrasts(self):
        r = self.rows
        pairs = {k: v for k, v in r.planned_pairs().items() if not k.startswith("far")}
        clean = self.share < 0.25
        tracked_low = self.pitch_hz < HIGH_HZ
        return {
            "bump_db": {name: by_archive(r, self.bump, a, b) for name, (a, b) in pairs.items()},
            "share_of_calls_with_a_bump": {name: by_archive(r, self.share, a, b) for name, (a, b) in pairs.items()},
            "harmonic_contrast_where_under_a_quarter_of_calls_have_a_bump": {
                "recordings": int(clean.sum()),
                **{name: by_archive(r, r.harmonic, a, b, clean) for name, (a, b) in pairs.items()},
            },
            "harmonic_contrast_where_no_call_has_a_bump": {
                "recordings": int((self.share == 0).sum()),
                **{name: by_archive(r, r.harmonic, a, b, self.share == 0) for name, (a, b) in pairs.items()},
            },
            "harmonic_contrast_where_the_recording_is_tracked_under_723hz": {
                "recordings": int(tracked_low.sum()),
                **{name: by_archive(r, r.harmonic, a, b, tracked_low) for name, (a, b) in pairs.items()},
            },
        }

    def pitch_if_bumps_are_halved(self):
        """Pitch per recording if every call with a bump is taken to be an octave lower than the comb said."""
        r = self.rows
        fixed = np.array(
            [np.median(12 * np.log2(np.where(c[:, 0] >= self.BUMP_DB, c[:, 1] / 2, c[:, 1]) / 440)) for c in self.calls]
        )
        as_tracked = np.array([np.median(12 * np.log2(c[:, 1] / 440)) for c in self.calls])
        pairs = {k: v for k, v in r.planned_pairs().items() if not k.startswith("far")}
        return {
            "as_tracked": {name: by_archive(r, as_tracked, a, b) for name, (a, b) in pairs.items()},
            "bumps_halved": {name: by_archive(r, fixed, a, b) for name, (a, b) in pairs.items()},
        }


class SelfCheck:
    """Made-up voices at 600 Hz with weaker peaks halfway between the harmonics: what the comb and the bump say."""

    def __init__(self):
        self.meter, self.rng = HalfSteps(), np.random.default_rng(0)

    def voice(self, between_db, hiss_db, hz=600, seconds=0.25):
        count = int(seconds * SR)
        t = np.arange(count) / SR
        y = np.zeros(count)
        for k in range(1, int(7500 / hz) + 1):
            for at, gain in ((k * hz, 1.0), ((k - 0.5) * hz, 0.0 if between_db is None else 10 ** (-between_db / 20))):
                y += gain * np.exp(-0.5 * ((at - 1500) / 1100) ** 2) * np.sin(2 * np.pi * at * t + self.rng.uniform(0, 6.28))
        hiss = self.rng.standard_normal(count)
        y = y + hiss * np.sqrt(np.mean(y**2) / np.mean(hiss**2)) * 10 ** (-hiss_db / 20)
        lead = SR // 4
        return np.r_[np.zeros(lead), y, np.zeros(lead)], lead // HOP, (lead + count) // HOP

    def report(self):
        out = {}
        for between in (None, 20, 12, 6):
            for hiss in (20, 5):
                y, start, stop = self.voice(between, hiss)
                bump, hz = self.meter.of(y, start, stop)
                name = f"peaks between at {'none' if between is None else f'-{between} dB'}, hiss at -{hiss} dB"
                out[name] = {"tracked_hz": round(hz), "bump_db": round(bump, 1)}
        return out


class PitchHumps:
    """Where each recording's calls sit: the share tracked under 580 Hz and the share at 740 Hz or over."""

    def __init__(self, study):
        self.rows = study.rows
        self.low = np.array([float((c[:, 1] < HUMP_LOW_HZ).mean()) for c in study.calls])
        self.high = np.array([float((c[:, 1] >= HUMP_HIGH_HZ).mean()) for c in study.calls])
        self.calls = study.calls

    def upper_hump(self):
        """Recordings whose pitch as measured is 723 Hz or over: how many, when, how rough and how long."""
        r = self.rows
        high = 440 * 2 ** (r.measure("pitch", raw=True) / 12) >= HIGH_HZ
        winter = np.isin(r.month, (11, 12, 1, 2))
        out = {}
        for name, mask in (("coast", r.coast), ("West", r.west), ("East", r.east)):
            mine = mask & high
            out[name] = {
                "share_of_recordings": round(float(high[mask].mean()), 3),
                "share_of_winter_recordings": round(float(high[mask & winter].mean()), 3),
                "contrast_db": round(float(r.harmonic_raw[mine].mean()), 2),
                "contrast_db_of_the_rest": round(float(r.harmonic_raw[mask & ~high].mean()), 2),
                "length_ms": round(float(10 * 2 ** r.measure("duration", raw=True)[mine].mean())),
            }
        return out

    def report(self):
        r = self.rows
        pairs = {k: v for k, v in r.planned_pairs().items() if not k.startswith("far")}
        edges = [260, 420, 500, 580, 660, 740, 820, 951]
        shares = {}
        for name, mask in (("East", r.east), ("West", r.west), ("coast", r.coast)):
            for archive in ARCHIVES:
                hz = np.concatenate([c[:, 1] for c, m in zip(self.calls, mask & (r.archive == archive)) if m])
                shares[f"{name}, archive {archive}"] = [round(float(v), 3) for v in np.histogram(hz, edges)[0] / len(hz)]
        return {
            "edges_hz": edges,
            "upper_hump": self.upper_hump(),
            "share_of_calls_by_band": shares,
            "share_of_calls_under_580hz": {k: by_archive(r, self.low, a, b) for k, (a, b) in pairs.items()},
            "share_of_calls_at_740hz_or_over": {k: by_archive(r, self.high, a, b) for k, (a, b) in pairs.items()},
        }


def main():
    study = HalfStepStudy()
    found = {
        "self_check": SelfCheck().report(),
        "by_place": study.by_place(),
        "contrasts": study.contrasts(),
        "pitch_in_semitones": study.pitch_if_bumps_are_halved(),
        "pitch_humps": PitchHumps(study).report(),
    }
    (HERE / "audit0345_halfsteps.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found["self_check"], indent=1))
    print(json.dumps(found["by_place"], indent=1))
    print(json.dumps(found["pitch_humps"]["upper_hump"], indent=1))
    print(json.dumps(found["pitch_humps"]["share_of_calls_by_band"], indent=1))
    for part in ("share_of_calls_under_580hz", "share_of_calls_at_740hz_or_over"):
        print("##", part)
        for name, gap in found["pitch_humps"][part].items():
            show(name, gap)
    for section in ("contrasts", "pitch_in_semitones"):
        for part, places in found[section].items():
            print("##", part, places.get("recordings", ""))
            for name, gap in places.items():
                if name != "recordings":
                    show(name, gap)


if __name__ == "__main__":
    main()
