# 0628 · Plan — Carrion and Hooded Crows across the European hybrid zone

**Pre-registration (written before running `run.py`).**

## Questions

1. **Overall vocal divergence (Q2a):** Using model-free physical acoustic features (no BirdNET species supervision), do European Carrion Crows (*Corvus corone*) and Hooded Crows (*Corvus cornix*) differ reliably in pitch, roughness, duration, spectral centroid, or band balance across independent recordists?
2. **Sharp step at the hybrid zone vs. smooth isolation-by-distance (Q2b):** When pairs of recordists are matched on geographic distance (**50–350 km** apart), do **cross-species pairs** straddling the Central European hybrid zone differ acoustically *more* than **same-species pairs** the same distance apart on either side? And how do acoustic features behave as a function of signed distance (km) from the Elbe–Alpine hybrid line?
3. **Within-species regional accents (Q2c):** Inside Carrion Crow alone (UK vs. France/West vs. Germany/Central) and Hooded Crow alone (Scandinavia vs. Central Europe vs. East/South Europe), do regional pitch or roughness accents appear?

## Recording selection & controls

- Query `data/corvid.db` for all downloaded European (`35 <= lat <= 72`, `-12 <= lng <= 45`) `carrion-crow` and `hooded-crow` recordings, resolving `lng` from `raw->>'lon'` when `recordings.lng` is null.
- Cap at **3 recordings per recordist** (deterministic RNG seed `628`) so prolific individual recordists cannot dominate the sample; aggregate all statistics to **one mean vector per recordist**.
- Bandpass all audio to **300–4,500 Hz** (16 kHz mono, first 45 s), extract up to 8 isolated harmonic calls per recording, and measure 6 model-free features: `pitch_cep_st` (cepstral harmonic spacing 180–980 Hz), `roughness_db`, `duration_ms`, `fwhm_ms`, `centroid_hz`, `low_mid_ratio`, plus `snr_db`.
- Evaluate:
  - Recordist-level bootstrap 95% CIs & two-sided permutation tests (5,000 shuffles) for every feature.
  - 5-fold recordist-grouped cross-validated logistic regression (`AUC` and balanced accuracy) on the 6 acoustic features, compared against an SNR-only baseline and checked separately inside Xeno-canto vs. other archives.
  - Distance-matched step test (50–350 km): mean standardized Euclidean acoustic distance of cross-species pairs vs. same-species pairs, with a 2,000-draw recordist-level permutation test (shuffling species labels across recordists within the 350 km corridor).

## Decision rules

- **Vocal divergence passes** if the 6-feature model-free classifier achieves recordist-grouped AUC ≥ 0.65 (perm *p* < 0.01), beats SNR-only, and holds in both Xeno-canto and other archives.
- **Hybrid-zone step passes** if cross-species pairs 50–350 km apart have significantly greater acoustic distance than distance-matched same-species pairs (perm *p* < 0.01) AND the distance-to-boundary transect shows a step at the hybrid zone rather than a flat line.
