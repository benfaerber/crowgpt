"""Part B, a bench test: what 0326's comb reads on made-up calls whose harmonic spacing is known.

Each call is a stack of harmonics under one broad resonance near 1.5 kHz, 200 ms long, in noise 20 dB down,
which is roughly what the spectra of real calls of both species look like. The spacing runs from 200 to 800 Hz.
The same calls go through this audit's own spectrum-period estimate, to show it has no such slip.
"""

import json
import sys

import numpy as np
from audit_core import AUDIT, ROOT

sys.path.insert(0, str(ROOT / "experiments" / "0326-do-neighbours-sound-alike"))

from calls import HOP, SR, PitchTracker  # noqa: E402

from audit_fishpitch import SpacingBySpectrumPeriod, Spectra  # noqa: E402

SPACINGS = (200, 230, 260, 285, 300, 320, 350, 380, 420, 470, 520, 580, 650, 700, 750, 800)
TRIALS = 40


class MadeUpCall:
    """Harmonics of one spacing with a slow fall, shaped by a resonance, in white noise."""

    SECONDS = 0.2
    PAD = 0.3

    def __init__(self, spacing, rng, resonance=1500.0, width=450.0, snr_db=20.0):
        t = np.arange(int(self.SECONDS * SR)) / SR
        glide = spacing * (1 + 0.06 * (0.5 - t / self.SECONDS))
        phase = 2 * np.pi * np.cumsum(glide) / SR
        centre = resonance * rng.uniform(0.9, 1.1)
        wave = np.zeros_like(t)
        for k in range(1, int(5000 / spacing) + 1):
            weight = np.exp(-0.5 * ((k * spacing - centre) / width) ** 2) + 0.03
            wave += weight * np.sin(k * phase + rng.uniform(0, 2 * np.pi))
        wave *= np.hanning(len(wave)) ** 0.5
        noise = rng.normal(0, 1, int((self.SECONDS + 2 * self.PAD) * SR))
        noise *= np.sqrt(np.mean(wave**2)) / np.sqrt(np.mean(noise**2)) * 10 ** (-snr_db / 20)
        start = int(self.PAD * SR)
        noise[start : start + len(wave)] += wave
        self.y = noise.astype("f4")
        self.frames = (start // HOP + 2, (start + len(wave)) // HOP - 2)


class Bench:
    def __init__(self):
        self.tracker, self.period = PitchTracker(), SpacingBySpectrumPeriod()
        self.rng = np.random.default_rng(346)

    def one(self, spacing):
        call = MadeUpCall(spacing, self.rng)
        hz, _ = self.tracker.track(call.y, *call.frames)
        strongest, _, _ = self.period.of(Spectra(call.y), np.arange(*call.frames))
        return float(np.median(hz)), strongest

    def run(self):
        out = {}
        for spacing in SPACINGS:
            found = np.array([self.one(spacing) for _ in range(TRIALS)])
            ratio = found[:, 0] / spacing
            out[str(spacing)] = {
                "meter_median_hz": round(float(np.median(found[:, 0]))),
                "meter_right_within_6_percent": round(float(np.mean(np.abs(ratio - 1) < 0.06)), 2),
                "meter_reads_3_times": round(float(np.mean(np.abs(ratio - 3) < 0.18)), 2),
                "meter_reads_something_else": round(float(np.mean((np.abs(ratio - 1) >= 0.06) & (np.abs(ratio - 3) >= 0.18))), 2),
                "spectrum_period_median_hz": round(float(np.median(found[:, 1]))),
                "spectrum_period_right_within_6_percent": round(float(np.mean(np.abs(found[:, 1] / spacing - 1) < 0.06)), 2),
            }
        return out


if __name__ == "__main__":
    found = Bench().run()
    (AUDIT / "audit_synthetic.json").write_text(json.dumps(found, indent=1) + "\n")
    for spacing, row in found.items():
        print(spacing, row)
