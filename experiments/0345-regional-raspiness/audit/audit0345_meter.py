"""Part B: does the comb's harmonic contrast move with pitch, glide or length on its own, and is removing a line enough?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, NAMES, AuditRows, by_archive, show
from audit0345_recompute import PersonPlaces, TransferSkill
from calls import HOP, SR, PitchTracker
from measure import MEASURED, stored
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

SHAPE = ("pitch", "pitch_rise", "pitch_fall", "duration", "peak_position")
PAIRS = ("coast against East", "coast against West", "West against East", "far Northeast against rest of East")


class Voice:
    """A made-up caw: harmonics under a fixed spectral hump, with a glide, cycle-to-cycle wobble and added hiss."""

    HUMP_HZ, HUMP_WIDTH = 1500, 1100
    LEAD = SR // 4

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def make(self, hz, seconds, glide_semitones=0.0, wobble=0.0, hiss_db=None):
        count = int(seconds * SR)
        t = np.arange(count) / count
        pitch = hz * 2 ** (glide_semitones * (t - 0.5) / 12)
        if wobble:
            cycles = int(seconds * hz) + 2
            steps = 1 + wobble * self.rng.standard_normal(cycles)
            pitch = pitch * np.interp(np.arange(count), np.linspace(0, count, cycles), steps)
        phase = 2 * np.pi * np.cumsum(pitch) / SR
        y = np.zeros(count)
        for k in range(1, int(7500 / hz) + 1):
            at = k * pitch
            y += np.exp(-0.5 * ((at - self.HUMP_HZ) / self.HUMP_WIDTH) ** 2) * np.sin(k * phase)
        y *= np.hanning(count) ** 0.25
        if hiss_db is not None:
            hiss = self.rng.standard_normal(count)
            y = y + hiss * np.sqrt(np.mean(y**2) / np.mean(hiss**2)) * 10 ** (-hiss_db / 20)
        return np.r_[np.zeros(self.LEAD), y, np.zeros(self.LEAD)], self.LEAD // HOP, (self.LEAD + count) // HOP


class MeterOnMadeUpVoices:
    """The comb's reading of voices whose roughness is fixed while pitch, glide and length change."""

    PITCHES = (350, 420, 500, 600, 720)
    REPEATS = 12

    def __init__(self):
        self.tracker = PitchTracker()

    def reading(self, **kind):
        found = []
        for seed in range(self.REPEATS):
            y, start, stop = Voice(seed).make(**kind)
            found.append(np.median(self.tracker.track(y, start, stop)[1]))
        return round(float(np.mean(found)), 2)

    def by_pitch(self, **kind):
        return {str(hz): self.reading(hz=hz, seconds=0.25, **kind) for hz in self.PITCHES}

    def report(self):
        out = {
            "by_pitch_hiss_at_minus_3db": self.by_pitch(hiss_db=-3),
            "by_pitch_hiss_at_10db": self.by_pitch(hiss_db=10),
            "by_pitch_hiss_at_20db": self.by_pitch(hiss_db=20),
            "by_pitch_wobble_of_2_percent": self.by_pitch(wobble=0.02),
            "by_pitch_wobble_of_4_percent": self.by_pitch(wobble=0.04),
            "by_pitch_wobble_of_8_percent": self.by_pitch(wobble=0.08),
            "by_pitch_wobble_of_4_percent_and_hiss_at_5db": self.by_pitch(wobble=0.04, hiss_db=5),
            "by_length_at_500hz_wobble_of_4_percent": {
                str(s): self.reading(hz=500, seconds=s, wobble=0.04) for s in (0.12, 0.2, 0.3, 0.45)
            },
            "by_glide_at_500hz_hiss_at_15db": {
                str(g): self.reading(hz=500, seconds=0.25, glide_semitones=g, hiss_db=15) for g in (-6, -3, 0, 3, 6)
            },
            "by_length_at_500hz_hiss_at_15db": {
                str(s): self.reading(hz=500, seconds=s, hiss_db=15) for s in (0.12, 0.2, 0.3, 0.45)
            },
            "by_length_at_500hz_glide_of_3_hiss_at_15db": {
                str(s): self.reading(hz=500, seconds=s, glide_semitones=3, hiss_db=15) for s in (0.12, 0.2, 0.3, 0.45)
            },
        }
        for name in [k for k in out if k.startswith("by_pitch")]:
            readings = out[name]
            octaves = np.log2(self.PITCHES[-1] / self.PITCHES[0])
            out[name]["db_per_semitone"] = round((readings["720"] - readings["350"]) / (12 * octaves), 3)
        return out


class WithinRecordings:
    """Call against call inside one recording: how contrast moves with pitch, glide and length there."""

    def __init__(self, rows):
        done = stored(MEASURED)
        x, y = [], []
        for rid in rows.ids:
            calls = done[int(rid)]["measures"]
            calls = calls[np.isfinite(calls[:, : NAMES.index("onset_spacing")]).all(1)]
            if len(calls) < 4:
                continue
            centred = calls - calls.mean(0)
            pitch, rise, fall = (centred[:, NAMES.index(k)] for k in ("pitch", "pitch_rise", "pitch_fall"))
            x.append(np.column_stack([pitch, rise, fall, centred[:, NAMES.index("duration")]]))
            y.append(centred[:, NAMES.index("harmonic_contrast")])
        self.x, self.y, self.recordings = np.vstack(x), np.concatenate(y), len(x)

    def report(self):
        slope, *_ = np.linalg.lstsq(self.x, self.y, rcond=None)
        left = self.y - self.x @ slope
        return {
            "recordings": self.recordings,
            "calls": int(len(self.y)),
            "db_per_semitone_of_pitch": round(float(slope[0]), 3),
            "db_per_semitone_of_rise": round(float(slope[1]), 3),
            "db_per_semitone_of_fall": round(float(slope[2]), 3),
            "db_per_doubling_of_length": round(float(slope[3]), 3),
            "share_of_call_to_call_variance_explained": round(float(1 - left.var() / self.y.var()), 3),
        }


class BetweenRecordings:
    """Recording against recording: the line the experiment removed, and a model that may bend."""

    def __init__(self, rows):
        self.rows = rows
        self.x = np.column_stack([rows.measure(k) for k in SHAPE])
        self.x = np.where(np.isfinite(self.x), self.x, np.nan)
        self.y = rows.harmonic

    def line(self):
        have = np.isfinite(self.x).all(1)
        x = np.column_stack([self.x[have], np.ones(have.sum())])
        slope, *_ = np.linalg.lstsq(x, self.y[have], rcond=None)
        return {name: round(float(s), 3) for name, s in zip(SHAPE, slope)}

    def bent(self, fit_on=None):
        r, out = self.rows, np.full(len(self.y), np.nan)
        fit_on = np.ones(len(self.y), bool) if fit_on is None else fit_on
        for archive in ARCHIVES:
            mine = np.flatnonzero(r.archive == archive)
            for train, test in GroupKFold(10).split(self.x[mine], self.y[mine], r.person[mine]):
                train = mine[train][fit_on[mine[train]]]
                model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=5, random_state=0)
                model.fit(self.x[train], self.y[train])
                out[mine[test]] = self.y[mine[test]] - model.predict(self.x[mine[test]])
        return out

    def share(self, left):
        return round(float(1 - np.var(left) / np.var(self.y)), 3)


class AfterRemoval:
    def __init__(self, rows):
        self.rows = rows
        self.pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}

    def places(self, values, keep=None):
        return {name: by_archive(self.rows, values, here, there, keep) for name, (here, there) in self.pairs.items()}

    def across(self, values):
        r, out = self.rows, {}
        for fit, held in (ARCHIVES, ARCHIVES[::-1]):
            inside = PersonPlaces(r.person[r.archive == fit], r.cell[r.archive == fit], values[r.archive == fit])
            keep = r.only_in(held)
            outside = PersonPlaces(r.person[keep], r.cell[keep], values[keep])
            out[f"drawn from {fit}, scored on {held}"] = TransferSkill(inside, outside).report()
        return out

    def thirds(self, values, by):
        """The contrasts among recordings alike in pitch or in length."""
        r, third = self.rows, np.full(len(self.rows), -1)
        for archive in ARCHIVES:
            mine = (r.archive == archive) & np.isfinite(by)
            low, high = np.percentile(by[mine], [100 / 3, 200 / 3])
            third[mine] = (by[mine] > low).astype(int) + (by[mine] > high).astype(int)
        return {name: self.places(values, third == n) for n, name in enumerate(("lowest third", "middle third", "highest third"))}


def main():
    rows = AuditRows()
    between, after = BetweenRecordings(rows), AfterRemoval(rows)
    bent, bent_east = between.bent(), between.bent(fit_on=rows.east)
    found = {
        "made_up_voices": MeterOnMadeUpVoices().report(),
        "call_against_call_inside_recordings": WithinRecordings(rows).report(),
        "line_between_recordings_db_per_unit": between.line(),
        "bent_model_removed": {
            "share_of_variance_explained": between.share(bent),
            "across_archives": after.across(bent),
            "places": after.places(bent),
        },
        "bent_model_learned_in_the_East_only": {"places": after.places(bent_east)},
        "within_thirds_of_pitch_as_measured": after.thirds(rows.harmonic_raw, rows.measure("pitch", raw=True)),
        "within_thirds_of_length_as_measured": after.thirds(rows.harmonic_raw, rows.measure("duration", raw=True)),
        "shape_as_measured_by_place": {
            name: after.places(rows.measure(name, raw=True)) for name in SHAPE
        },
        "shape_average_as_measured": {
            name: round(float(np.nanmean(rows.measure(name, raw=True))), 3) for name in SHAPE
        },
    }
    (HERE / "audit0345_meter.json").write_text(json.dumps(found, indent=1) + "\n")
    for section in ("made_up_voices", "call_against_call_inside_recordings", "line_between_recordings_db_per_unit", "shape_average_as_measured"):
        print("##", section, json.dumps(found[section], indent=1))
    print("## bent model removed", found["bent_model_removed"]["share_of_variance_explained"], json.dumps(found["bent_model_removed"]["across_archives"]))
    for name, gap in found["bent_model_removed"]["places"].items():
        show(name, gap)
    print("## bent model learned in the East only")
    for name, gap in found["bent_model_learned_in_the_East_only"]["places"].items():
        show(name, gap)
    for section in ("within_thirds_of_pitch_as_measured", "within_thirds_of_length_as_measured", "shape_as_measured_by_place"):
        print("##", section)
        for part, places in found[section].items():
            for name, gap in places.items():
                show(f"{part} / {name}", gap)


if __name__ == "__main__":
    main()
