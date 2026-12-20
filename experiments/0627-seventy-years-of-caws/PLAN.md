# 0627 · Plan — Seventy years of American Crow calls (1948–2026)

**Pre-registration (written before running `run.py`).**

## Questions

1. **Temporal drift (Q1a):** Holding region fixed to the East (east of 98°W, where historical coverage is deepest) and band-limiting every recording to a common archival passband (350–4,200 Hz), have American Crow **pitch** (log2 Hz → semitones), **harmonic roughness** (harmonic contrast in dB), or **call duration** (ms) shifted over 70+ years (`1948–1999` vs. `2016–2026`, and continuous trend per decade)?
2. **Historical stability of the West–East accent (Q1b):** Did the ~1.3-semitone West-vs-East pitch gap already exist in older recordings (`1948–2015`, and separately `1948–2004`), or did it appear recently?

## Recording selection & anonymity

- Query `data/corvid.db` for all downloaded American Crow recordings (`slug = 'american-crow'` or `species LIKE '%American Crow%'` or `species = 'Corvus brachyrhynchos'`) with a valid file on disk and a valid year in `1948..2026`.
- Resolve longitude from `recordings.lng`, falling back to `raw->>'lon'` / `raw->>'lng'` when `lng` is null.
- Keep **all** eligible recordings from `1948–2015` (maximizing historical power), plus a deterministic stratified sample of up to **600 recordings per modern era** (`2016–2020`, `2021–2026`, capped at 2 per recordist, balanced West/East) so modern archives are compared through the exact same extractor and archival passband.
- Collapse multiple recordings by the same recordist by averaging measurements within `(recordist, era, region)` before computing era means, slopes, and recordist-level bootstrap 95% intervals (5,000 resamples).

## Acoustic pipeline & gear controls

- Decode up to the first 60 s of each recording to mono 16 kHz float32 (`ffmpeg`).
- **Common archival passband:** Apply a 4th-order zero-phase Butterworth bandpass at **350–4,200 Hz** to every waveform (1948 and 2026 alike) so tape roll-off above 4.2 kHz and low-frequency rumble cannot create a fake decade effect.
- Detect up to 8 clearest isolated calls per recording (10 ms frames, 700–3,800 Hz band energy, SNR ≥ 12 dB above 20th-percentile floor, duration 80–800 ms, isolated flanks).
- On each detected call measure:
  1. **`pitch_cep` (primary pitch):** Spectrum-ripple cepstrum spacing (`SpacingBySpectrumPeriod` over 500–3,800 Hz, 180–1,000 Hz search range) — robust to rough voices and independent of `0326`'s comb tracker.
  2. **`pitch_comb` (secondary pitch):** `0326`-style comb harmonic tracker (300–1,000 Hz) for direct comparability with `0326`/`0331`.
  3. **`roughness_db`:** Harmonic-to-interharmonic spectral contrast (dB; lower = rougher).
  4. **`duration_ms`:** Full-width at −10 dB from call peak (and SNR-robust FWHM at −6 dB).
  5. **`snr_db`:** Peak-to-floor SNR (used as a covariate control).
- **Mandatory archival-noise stress test (negative control):** Take 100 clean modern East recordings (`2021–2026`), extract real quiet noise segments from `1948–1989` recordings, mix that historical tape noise into the modern calls at matched median historical SNR, and re-measure pitch, roughness, and duration. Any observed 70-year shift that is smaller than or in the same direction as the tape-noise artifact is flagged as a gear confound, not a crow change.
- **Within-archive check:** Repeat Q1a inside Macaulay Library alone (`1949–2026`) so archive-composition shifts cannot explain any trend.
- **Seasonal check:** Repeat Q1a excluding winter (Dec–Feb) to guard against the `0325` winter-duration effect.

## Decision rules

- **Temporal drift passes** if an East-only era contrast (`2016–2026` minus `1948–1999`) has recordist-bootstrap 95% CI excluding zero, permutation *p* < 0.05 (5,000 recordist shuffles), survives SNR/season adjustment, replicates inside Macaulay Library alone, AND clearly exceeds the measured archival-tape-noise artifact.
- **Historical West–East stability passes** if `1948–2015` (and `1948–2004` descriptively) shows a West < East pitch gap consistent in sign and magnitude with the modern ~1.3 semitone accent.
