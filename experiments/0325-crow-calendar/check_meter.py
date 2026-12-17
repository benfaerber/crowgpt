"""Known-answer check of the call meter on synthetic harmonic calls in noise."""

import numpy as np
from scipy.signal import butter, sosfilt

from calls import BAND, SR, CallMeter


def synthetic_call(pitch: float, milliseconds: float, harmonic_to_noise_db: float, rng) -> np.ndarray:
    t = np.arange(int(milliseconds / 1000 * SR)) / SR
    tone = sum(np.sin(2 * np.pi * pitch * h * t + rng.uniform(0, 6)) / (1 + abs(h - 3)) for h in range(1, 9))
    noise = sosfilt(butter(4, BAND, btype="bandpass", fs=SR, output="sos"), rng.normal(size=len(t)))
    ramp = np.minimum(1, np.minimum(np.arange(len(t)), np.arange(len(t))[::-1]) / (0.02 * SR))
    mixed = tone / tone.std() + noise / noise.std() * 10 ** (-harmonic_to_noise_db / 20)
    return mixed / mixed.std() * ramp


def main() -> None:
    rng = np.random.default_rng(0)
    for pitch in (420, 550, 700, 820):
        for milliseconds in (150, 300):
            for ratio in (0, 10, 20):
                wave = rng.normal(size=SR * 6) * 0.02
                for k in range(6):
                    call, start = synthetic_call(pitch, milliseconds, ratio, rng), int((0.5 + 0.8 * k) * SR)
                    wave[start:start + len(call)] += call
                found = CallMeter(wave).calls()
                print(f"{pitch} Hz {milliseconds} ms {ratio} dB: {len(found)} of 6,",
                      f"{np.median([c.duration_ms for c in found]):.0f} ms,",
                      f"{np.nanmedian([c.pitch_hz for c in found]):.0f} Hz,",
                      f"periodicity {np.median([c.tonality for c in found]):.2f}")


if __name__ == "__main__":
    main()
