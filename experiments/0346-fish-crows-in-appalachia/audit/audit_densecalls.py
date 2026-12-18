"""Part B, second half: are calls with Fish Crow spacing hiding in the sample, in the patch more than around it?

Calls filed as Fish Crow have partials 250 to 400 Hz apart, and 0326's comb reads them either there or at three
times that. Either way the spectrum's own period gives them away. Every recording of the patch and of the pieces
around it is read again call by call, flagged when most of its calls have partials that close, and the contrast
is taken again without the flagged recordings, and on the independent estimates in place of the meter.
"""

import json
import os
import pickle
from multiprocessing import Pool

import numpy as np
from audit_core import AUDIT, AuditContrast, AuditHeard, AuditLists, AuditSample
from audit_fishpitch import FISH, AmericanWorker, extracted, semitones
from audit_fishpitch import Study as PitchStudy

WORKERS = 16
CLOSE_HZ = 450
WITHIN = 0.12
DRAWS = 4000


class Dense:
    """Whether a call, and a recording, has partials as close as a Fish Crow's.

    Loose: either the meter or the spectrum's period reads under 450 Hz, or the meter reads three times the period.
    Strict: the meter reads under 450 Hz and the spectrum's period agrees with it, or the meter reads three times it.
    """

    def __init__(self, strict):
        self.strict = strict

    def call(self, c):
        meter, period = c["meter_hz"], c["spectrum_period_hz"]
        if not np.isfinite(meter):
            return bool(not self.strict and period < CLOSE_HZ)
        tripled = meter >= 600 and abs(np.log(meter / period / 3)) < WITHIN
        if self.strict:
            low = meter < CLOSE_HZ and abs(np.log(meter / period)) < WITHIN
        else:
            low = meter < CLOSE_HZ or period < CLOSE_HZ
        return bool(low or tripled)

    def share(self, calls):
        return float(np.mean([self.call(c) for c in calls])) if calls else np.nan

    def recording(self, calls):
        return bool(calls) and self.share(calls) >= 0.5


class Calibration:
    """How often a flag fires on recordings filed as Fish Crow and on Xeno-canto's eastern American Crows."""

    def __init__(self, heard):
        self.fish = [r[FISH]["calls"] for r in heard["filed_as_fish_crow"] if r.get(FISH)]
        self.american = [r["calls"] for r in heard["eastern_american_crows"] if r["calls"]]

    def report(self, flag):
        fish, american = [flag.recording(c) for c in self.fish], [flag.recording(c) for c in self.american]
        high = [flag.recording(c) for c in self.fish if np.nanmedian(semitones([x["meter_hz"] for x in c])) >= semitones(600)]
        return {
            "fish_crow_recordings_flagged": [int(sum(fish)), len(fish)],
            "fish_crow_recordings_the_meter_reads_at_600_or_more_flagged": [int(sum(high)), len(high)],
            "american_crow_recordings_flagged": [int(sum(american)), len(american)],
            "fish_crow_calls_flagged": round(float(np.mean([flag.call(c) for r in self.fish for c in r])), 3),
            "american_crow_calls_flagged": round(float(np.mean([flag.call(c) for r in self.american for c in r])), 3),
        }


class WholeSides:
    """Every recording of the patch and around it, read call by call."""

    def __init__(self, sample):
        self.sample = sample
        self.rows = np.flatnonzero(sample.patch | sample.around)

    def heard(self, kept):
        if kept and os.path.exists(kept):
            with open(kept, "rb") as source:
                return pickle.load(source)
        cut = extracted()
        jobs = [{"id": int(self.sample.ids[i]), "peaks": cut[int(self.sample.ids[i])]["peaks"]} for i in self.rows]
        with Pool(WORKERS, initializer=AmericanWorker.start) as pool:
            found = pool.map(AmericanWorker.hear, jobs, chunksize=8)
        found = {r["id"]: r["calls"] for r in found}
        if kept:
            with open(kept, "wb") as target:
                pickle.dump(found, target)
        return found


class Study:
    KEYS = ("meter_hz", "spectrum_period_hz", "yin_hz")
    FLAGS = {"loose": Dense(strict=False), "strict": Dense(strict=True)}

    def __init__(self):
        self.sample = s = AuditSample()
        self.contrast = AuditContrast(s)
        self.kind = AuditLists(s).kind_of_recordings()
        self.none_heard = AuditHeard().none_heard(s.ids)
        self.calibration = Calibration(PitchStudy().heard())
        calls = WholeSides(s).heard(os.environ.get("AUDIT_SIDES"))
        self.calls = [calls.get(int(i), []) for i in s.ids]
        self.read = np.array([len(c) > 0 for c in self.calls])
        self.flagged = {name: np.array([flag.recording(c) for c in self.calls]) for name, flag in self.FLAGS.items()}
        self.touched = {name: np.array([flag.share(c) > 0 for c in self.calls]) for name, flag in self.FLAGS.items()}
        self.estimate = {key: np.array([self._median(c, key) for c in self.calls]) for key in self.KEYS}
        self.hz = 440 * 2 ** (s.raw_pitch / 12)

    @staticmethod
    def _median(calls, key):
        values = semitones([c[key] for c in calls]) if calls else np.array([np.nan])
        return float(np.nanmedian(values)) if np.isfinite(values).any() else np.nan

    def masks(self):
        s = self.sample
        out = {"patch": s.patch, "around": s.around}
        for side, mask in (("patch", s.patch), ("around", s.around)):
            for kind in ("clear", "country", "unknown"):
                out[f"{side}, {kind}"] = mask & (self.kind == kind)
            out[f"{side}, a faint Fish Crow heard"] = mask & ~self.none_heard
            out[f"{side}, archive A"] = mask & (s.archive == "A")
            out[f"{side}, archive B"] = mask & (s.archive == "B")
        return out

    def rates(self, name):
        s, flagged = self.sample, self.flagged[name]
        out = {}
        for where, mask in self.masks().items():
            have = mask & self.read
            out[where] = {
                "recordings": int(have.sum()),
                "flagged": int((have & flagged).sum()),
                "share": round(float((have & flagged).sum() / max(1, have.sum())), 4),
                "people": len(set(s.person[have])),
                "people_flagged": len(set(s.person[have & flagged])),
            }
        return out

    def excess(self, name):
        """Share of recordings flagged in the patch minus around it, people drawn again."""
        s, flagged = self.sample, self.flagged[name]
        people, who = np.unique(s.person, return_inverse=True)
        tally = [
            np.bincount(who[mask & self.read & extra], minlength=len(people))
            for mask in (s.patch, s.around)
            for extra in (flagged, np.ones(len(flagged), bool))
        ]
        pick = np.random.default_rng(20261218).integers(0, len(people), (DRAWS, len(people)))
        rate = lambda rows: tally[0][rows].sum(-1) / tally[1][rows].sum(-1) - tally[2][rows].sum(-1) / tally[3][rows].sum(-1)  # noqa: E731
        low, high = np.percentile(rate(pick), [2.5, 97.5])
        return [round(float(v), 4) for v in (rate(slice(None)), low, high)]

    def stored_against_reread(self):
        s = self.sample
        both = (s.patch | s.around) & np.isfinite(self.estimate["meter_hz"])
        gap = np.abs(self.estimate["meter_hz"][both] - s.raw_pitch[both])
        return {
            "recordings": int(both.sum()),
            "largest_difference_semitones": round(float(gap.max()), 4),
            "differing_by_more_than_0.01": int((gap > 0.01).sum()),
        }

    def contrasts(self):
        s, c = self.sample, self.contrast
        out = {"meter_conditions_removed_all": c.patch_gap(s.pitch), "meter_as_measured": c.patch_gap(s.raw_pitch)}
        for name in self.FLAGS:
            out[f"meter_conditions_removed_without_{name}_flagged"] = c.patch_gap(s.pitch, ~self.flagged[name])
            out[f"meter_conditions_removed_no_call_{name}_flagged"] = c.patch_gap(s.pitch, ~self.touched[name])
        for key in ("spectrum_period_hz", "yin_hz"):
            out[f"{key}_as_measured"] = c.patch_gap(self.estimate[key])
            out[f"{key}_as_measured_without_loose_flagged"] = c.patch_gap(self.estimate[key], ~self.flagged["loose"])
        return out

    def high_tail(self):
        """Recordings the meter reads at 760 Hz or more: how many are closely spaced calls read three times too high."""
        s, out = self.sample, {}
        for side, mask in (("patch", s.patch), ("around", s.around)):
            high = mask & (self.hz >= 760)
            out[side] = {
                "recordings_at_760_or_more": int(high.sum()),
                "share_of_side": round(float(high.sum() / mask.sum()), 4),
            } | {f"{name}_flagged": int((high & flagged).sum()) for name, flagged in self.flagged.items()}
        return out

    def flagged_readings(self, name):
        """Where the meter puts the flagged recordings of each side."""
        s, flagged, out = self.sample, self.flagged[name], {}
        for side, mask in (("patch", s.patch), ("around", s.around)):
            hz = self.hz[mask & flagged]
            out[side] = {
                "under_450": int((hz < CLOSE_HZ).sum()),
                "450_to_600": int(((hz >= CLOSE_HZ) & (hz < 600)).sum()),
                "600_to_760": int(((hz >= 600) & (hz < 760)).sum()),
                "760_or_more": int((hz >= 760).sum()),
            }
        return out

    def quantiles(self):
        s = self.sample
        marks = [1, 5, 10, 25, 50, 75, 90, 95, 99]
        patch, around = (np.percentile(self.hz[m], marks) for m in (s.patch, s.around))
        return {
            f"p{q}": {"patch_hz": round(float(a)), "around_hz": round(float(b)), "semitones_apart": round(float(12 * np.log2(a / b)), 2)}
            for q, a, b in zip(marks, patch, around)
        }

    def low_readings(self):
        s = self.sample
        return {
            side: {
                "recordings": int(mask.sum()),
                "meter_under_450": int((mask & (self.hz < CLOSE_HZ)).sum()),
                "share": round(float((self.hz[mask] < CLOSE_HZ).mean()), 4),
            }
            for side, mask in (("patch", s.patch), ("around", s.around))
        }

    def report(self):
        out = {"reread_matches_the_stored_measures": self.stored_against_reread()}
        for name, flag in self.FLAGS.items():
            out[f"{name}_flag"] = {
                "on_known_recordings": self.calibration.report(flag),
                "in_the_sample": self.rates(name),
                "patch_minus_around_share_flagged": self.excess(name),
                "where_the_meter_puts_the_flagged": self.flagged_readings(name),
            }
        out["contrast"] = self.contrasts()
        out["high_tail"] = self.high_tail()
        out["meter_under_450_hz_in_the_sample"] = self.low_readings()
        out["quantiles_of_recordings_as_measured"] = self.quantiles()
        return out


if __name__ == "__main__":
    found = Study().report()
    (AUDIT / "audit_densecalls.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
