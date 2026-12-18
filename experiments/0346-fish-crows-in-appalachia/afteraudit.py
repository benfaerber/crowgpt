"""Added after the audit: its three main corrections, recomputed with this experiment's own code.

The audit found that two hexagons in south Florida count as clear, that the meter reads recordings filed as
Fish Crow in two lumps, and that it reads harmonics under about 300 Hz apart at three times their spacing.
"""

import json
import pickle

import numpy as np
from patchgap import HERE, NAMES, OUT, Sample  # isort: skip

from birdlists import Checklists
from calls import HOP, SR, PitchTracker
from knownfish import AMERICAN, FISH

SOUTH_FLORIDA = {(12, -8), (13, -8)}
PERCENTILES = (1, 5, 10, 25, 50, 75, 90, 95, 99)
LUMP_HZ = 600


def hertz(semitones):
    return round(float(440 * 2 ** (semitones / 12)))


class MadeUpCall:
    SECONDS, PAD, NOISE = 0.25, 0.3, 0.1
    SHAPES = {
        "flat": lambda k, hz: 1.0,
        "tilted": lambda k, hz: 1.0 / k,
        "resonant": lambda k, hz: float(np.exp(-0.5 * ((hz - 1500) / 450) ** 2) + 0.03),
    }

    def __init__(self, spacing, shape, rng):
        t = np.arange(int(self.SECONDS * SR)) / SR
        weight = self.SHAPES[shape]
        wave = sum(
            weight(k, k * spacing) * np.sin(2 * np.pi * k * spacing * t + rng.uniform(0, 2 * np.pi))
            for k in range(1, int(5000 / spacing) + 1)
        )
        wave = wave * np.hanning(len(wave)) ** 0.5
        pad = int(self.PAD * SR)
        y = rng.normal(0, 1, len(wave) + 2 * pad)
        y *= np.sqrt(np.mean(wave**2)) / np.sqrt(np.mean(y**2)) * self.NOISE
        y[pad : pad + len(wave)] += wave
        self.y, self.frames = y.astype("f4"), (pad // HOP + 2, (pad + len(wave)) // HOP - 2)


class MeterBench:
    SPACINGS, TRIALS = (200, 230, 260, 285, 300, 330, 400, 660), 20

    def __init__(self):
        self.tracker, self.rng = PitchTracker(), np.random.default_rng(346)

    def reading(self, spacing, shape):
        call = MadeUpCall(spacing, shape, self.rng)
        hz, _ = self.tracker.track(call.y, *call.frames)
        return float(np.median(hz))

    def run(self):
        out = {}
        for shape in MadeUpCall.SHAPES:
            for spacing in self.SPACINGS:
                read = np.array([self.reading(spacing, shape) for _ in range(self.TRIALS)]) / spacing
                out[f"{shape}, {spacing} Hz apart"] = {
                    "middle_reading_hz": round(float(np.median(read)) * spacing),
                    "read_right": round(float(np.mean(np.abs(read - 1) < 0.06)), 2),
                    "read_at_three_times": round(float(np.mean(np.abs(read - 3) < 0.18)), 2),
                }
        return out


class AfterAudit:
    def __init__(self):
        self.sample, self.lists = Sample(), Checklists()
        self.filed = pickle.loads((OUT / "filed-as-fish-crow.pkl").read_bytes())
        self.column = NAMES.index("pitch")

    def clear_without_south_florida(self):
        s = self.sample
        clear = self.lists.kind(s.cell) == "clear"
        there = np.array([tuple(int(v) for v in cell) in SOUTH_FLORIDA for cell in s.cell])
        return {
            "people_in_the_two_hexagons": len(set(s.person[there & clear & s.around])),
            "contrast": s.patch_gap(s.pitch[:, 0], clear & ~there),
        }

    def two_lumps(self):
        read = np.array(
            [
                440 * 2 ** (r[FISH]["measures"][self.column] / 12)
                for r in self.filed
                if r.get(FISH) is not None and np.isfinite(r[FISH]["measures"][self.column])
            ]
        )
        low, high = read[read < LUMP_HZ], read[read >= LUMP_HZ]
        return {
            "recordings": len(read),
            "under_600_hz": {"recordings": len(low), "middle_hz": round(float(np.median(low)))},
            "at_600_hz_or_more": {
                "recordings": len(high),
                "middle_hz": round(float(np.median(high))),
                "lowest_hz": round(float(high.min())),
                "highest_hz": round(float(high.max())),
            },
        }

    def slipped_through(self):
        return [
            {"recording": r["id"], "year": r["year"], "american_crow_windows_hz": hertz(r[AMERICAN]["measures"][self.column])}
            for r in self.filed
            if r["american_crow"] >= 0.5 and r["fish_crow"] < 0.25 and r.get(AMERICAN) is not None
        ]

    def shift_at_every_percentile(self):
        s, pitch = self.sample, self.sample.pitch[:, 0]
        return {
            f"p{q}": round(float(np.percentile(pitch[s.patch], q) - np.percentile(pitch[s.around], q)), 2)
            for q in PERCENTILES
        }


if __name__ == "__main__":
    check = AfterAudit()
    found = {
        "clear_hexagons_without_south_florida": check.clear_without_south_florida(),
        "recordings_filed_as_fish_crow_in_two_lumps": check.two_lumps(),
        "filed_as_fish_crow_and_passing_the_filter": check.slipped_through(),
        "patch_minus_around_semitones_at_each_percentile_of_recordings": check.shift_at_every_percentile(),
        "the_meter_on_made_up_calls": MeterBench().run(),
    }
    (HERE / "afteraudit.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
