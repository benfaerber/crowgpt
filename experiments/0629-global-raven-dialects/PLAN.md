# 0629 · Plan — Global Common Raven dialects and the California vs. Holarctic split

**Pre-registration (written before running `run.py`).**

## Questions

1. **Old World vs. New World (Q3a):** Do North American and European Common Ravens (*Corvus corax*) differ reliably in raven-tuned model-free acoustics (cepstral pitch 110–700 Hz, roughness, duration, spectral centroid, low/mid band ratio) AND in BirdNET embeddings of centered isolated calls — holding out recordists, and compared directly against raven-free background windows from the same recordings?
2. **California mtDNA clade vs. Holarctic clade inside North America (Q3b):** Common Ravens in North America carry two deeply diverged mitochondrial clades: the **California clade** (California, SW US, Great Basin south of ~42°N, west of ~109°W) and the **Holarctic clade** (Pacific NW/Alaska, northern Rockies, Canada, Northeast/Appalachia). Do California/SW ravens sound acoustically distinct from Holarctic North American ravens — both in physical acoustics and in BirdNET fingerprints — when holding out **recordists** and holding out **geographic 5°×5° blocks**, against a raven-free background control?
3. **Parallelism with American Crows (Q3c):** Inside North America, do Western ravens (`lng < -104`) differ from Eastern ravens (`lng > -98`) along the same low-pitch / high-roughness axis found in American Crows (`0326`/`0345`), or do ravens follow a different geographic structure?

## Recording selection & controls

- Query `data/corvid.db` for all downloaded geo-located Common Raven recordings (`slug = 'common-raven'` or `species IN ('Common Raven', 'Northern Raven', 'Corvus corax')`), resolving `lng` from `raw->>'lon'` when null.
- Partition into 5 macro-regions: `Europe` (`35..72°N, -12..45°E`), `NA_Cal_SW` (`15..42°N, -126..-109°W`), `NA_PNW_AK` (`>42°N, -170..-114°W`), `NA_Rockies_Int` (`15..65°N, -114..-100°W`, excluding `NA_Cal_SW`), `NA_East_NE` (`15..70°N, -100..-50°W`).
- Cap at **1 recording per recordist** for balanced regional sampling (up to **450 independent recordists per macro-region** → up to ~2,000 independent recordists) so every data point is a completely independent person!
- **Raven-tuned model-free acoustics:** Bandpass **150–4,000 Hz** (16 kHz mono, first 45 s), detect up to 8 isolated calls (SNR ≥ 12 dB, duration 80–1,200 ms), and estimate pitch via **cepstral harmonic spacing over 110–700 Hz** (solving the <300 Hz comb-aliasing bug that previously blocked Common Raven pitch!), plus harmonic contrast (`roughness_db`), `duration_ms`, `fwhm_ms`, `centroid_hz`, `low_mid_ratio`, and `snr_db`.
- **BirdNET 1024-d fingerprint + background control:** Because Common Raven is a **single BirdNET class** globally, BirdNET has zero species-label circularity here. For up to **250 independent recordists per region** (`Europe`, `NA_Cal_SW`, `NA_PNW_AK`, `NA_East_NE`), embed up to **2 centered isolated raven calls** (3 s window centered in silence, 48 kHz) AND **1 raven-free quiet/ambient segment** from the exact same recording (`bg_emb`). Fit recordist-grouped (and 5°×5° spatial-block-grouped) PCA(48) + LogisticRegression classifiers on call embeddings vs. background embeddings.

## Decision rules

- **Old World vs. New World** or **California vs. Holarctic** **passes** if:
  1. Recordist-grouped call-embedding AUC ≥ 0.70 (perm *p* < 0.01) AND exceeds same-recording background-embedding AUC by ≥ +10 percentage points, OR
  2. Model-free physical acoustics achieve recordist-grouped AUC ≥ 0.65 (perm *p* < 0.01) and beat SNR-only cleanly, with bootstrap 95% CIs on pitch/roughness excluding zero.
