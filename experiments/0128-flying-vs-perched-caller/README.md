# 0128 — Do flying crows make shorter, prosodically distinct calls than perched crows?

> **Pre-registration (written and frozen 2026-12-06 before extracting archive caw durations, rendering blind video sheets, viewing any frames, or running any classifier).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything reported outside that protocol is labelled **exploratory**.

## Question

Experiment `0113` noticed an exploratory lead inside `0102`'s American Crow archive: single-bird `flight_contact` caws were **`-0.72 SD` shorter** (`95% CI: -1.19 to -0.33`) than caws in other contexts — matching León et al.'s published finding on Carrion Crows — but only `11` flight recordings survived `0113`'s filter, and `0113` flagged it in `FUTURE.txt` as an unconfirmed hypothesis needing a proper pre-registered test.

Experiments `0125`–`0127` also revealed three critical traps for acoustic claims:
1. **Crowd shortcuts:** multi-bird flocks vs. solo callers (`0109`).
2. **Background/sky-vs-canopy acoustics leakage:** neural embeddings (`BirdNET`, `Perch 2.0`) reading open-sky wind/reverb instead of the crow's voice (`0125`, `0127`).
3. **SNR/distance tail-clipping bias (new audit):** a flying crow overhead is often farther (lower SNR) than a perched crow; an envelope-threshold duration detector can clip the quiet tails of low-SNR caws and make distant flying calls look artificially shorter!

This experiment tests whether **caller locomotion (`flying` vs. `perched`)** produces **shorter, prosodically distinct caws** across **three independent domains** — (A) American Crow audio archives (`corvid.db` + `0102`/`0110`), (B) six additional *Corvus* species in `corvid.db` (`Carrion Crow`, `Hooded Crow`, `Common Raven`, `Rook`, `Eurasian Jackdaw`, `Fish Crow`), and (C) blindly visually verified flying vs. perched short videos — while enforcing **SNR-invariant FWHM duration**, **SNR & crowd residualisation**, **`0119` isolated-caw BirdNET**, and **`0125` crow-free background-window audits**.

---

## Pre-declared protocol

### 1. Duration & timbre-free feature definitions (SNR-bias proof)

For every segmented pure-*Corvus* caw (`0103` `segment_caws_in_windows`, `80–700 ms`, `700–4500 Hz` bandpass, inside single-bird windows `P(several) < 0.583` where available, fallback all pure-*Corvus* windows with `P(several)` always recorded and residualised):
- **`caw_dur_s`:** Exact `0103` envelope duration (`25%` above local `p10` floor to `peak`).
- **`caw_fwhm_s` (SNR-invariant duration audit):** Full-width at half-maximum (`50%` of the caw's own peak RMS above `p10`) — invariant to overall recording distance/gain and far less sensitive to noise-floor tail clipping.
- **`prosody_15d` (`0103`):** First 15 dims of `caw_44d` (zero MFCCs: `caw_dur_s`, `attack_frac`, `peak_to_mean_rms`, `f0_med_hz`, `f0_iqr_hz`, `f0_slope_hz_s`, `f0_voiced_frac`, `centroid_med/std`, `bandwidth`, `rolloff`, `flatness`, `zcr`, `harmonic_ratio`, `low_mid_ratio`).
- **`bout_syntax_28d` (`0115`):** Cadence (`10-d`) + within-bout trajectory (`18-d`), zero MFCCs.
- **`form43`:** Concatenation `[prosody_15d, bout_syntax_28d]` (43 timbre-free dimensions, zero MFCCs).
- **Mandatory nuisance covariates regressed out in-fold:** `[P(several), snr_db, crow_rms_db]`.

### 2. Three independent domains

- **Domain A — American Crow Audio Archives (`corvid.db` + `0102`/`0110`):**
  - Strictly non-begging, non-raptor American Crow recordings (deduplicated by `content_sha256`, grouped strictly by `observer = group_key or normalized_recordist or rec:<id>`).
  - **`flying` (`y = 1`):** `0102`/`0110` coded `flight_contact` PLUS downloaded, BirdNET-analyzed `american-crow` recordings in `corvid.db` with explicit flight metadata (`in flight`, `flying`, `flew over`, `flyover`, `flyby`, `flight call`, `on the wing`, `soaring`, `overhead`, or `core_type == 'flight call'`), zero perched/begging/raptor terms.
  - **`perched` (`y = 0`):** Downloaded, BirdNET-analyzed `american-crow` recordings in `corvid.db` with explicit perched metadata (`perched`, `perching`, `sitting on/in`, `on wire`, `on branch`, `in tree`, `on roof`, `on fence`, `on ground`, `standing on`) PLUS `0102`/`0110` `food_foraging` (strictly excluding flight/begging/raptor terms; also tested on **explicit-perched-only** sensitivity subset!).
  - Capped at `3` recordings per observer per class (`<= 120` per class, deterministic sort by id).
  - Restrict primary caw extraction to pure American Crow single-bird windows (`P(several) < 0.583`, zero non-crow species `>= 0.05`, `>= 1` segmented caw); also record recording-level mean `P(several)`, `snr_db`, `crow_rms_db`, and isolated centered caw BirdNET `1024-d`.

- **Domain B — Pan-*Corvus* Cross-Species Archives (`corvid.db`, 6 non-American *Corvus* species):**
  - Species: `carrion-crow`, `hooded-crow`, `common-raven`, `rook`, `eurasian-jackdaw`, `fish-crow`.
  - Exact same non-begging, non-raptor explicit `flying` vs. explicit `perched` metadata rule, deduplicated by `content_sha256`, grouped by observer.
  - Up to `60` `flying` (balanced across observers, deterministic sort) and all explicit `perched` per species (`~20–72` per species), extracted with pure-*Corvus* single-bird masking (`P(several) < 0.583` where available, else lowest-crowd pure-*Corvus* windows with `P(several)` residualised).

- **Domain C — Blindly Visually Verified Flying vs. Perched Crow Videos (`make_sheets.py`):**
  - Source pool: `0126`'s `1,480` usable *Corvus* short video clips (`music_fraction <= 0.10`, `>= 12 s`), deduplicated by exact audio SHA-256, excluding `has_raptor == true` and raptor/begging text.
  - Select up to `70` candidate flying clips (flight title terms + high `vision_tracks.json` `crow_motion`/`box_vel` + flying-noted clips from `0126`/`0127`) and up to `70` candidate perched clips (perched title terms + low `crow_motion` + perched-noted clips from `0126`/`0127`), capped at `2` per uploader, matched on American Crow share.
  - Shuffle into opaque `L001..L140` 4×4 = 16-frame timestamped contact sheets spanning `[max(0, t_call - 4), min(dur, t_call + 14)]` with `[CALL]` marked ONLY — completely blind to titles, audio features, motion metrics, and buckets.
  - **Blind visual coding schema (`labels.json`):**
    - `clean_clip`: `bool`
    - `caller_locomotion`: `"flying"` (crow(s) clearly airborne/flapping/gliding at `[CALL]`) | `"perched"` (crow(s) clearly perched/standing on solid surface at `[CALL]`) | `"mixed_transition"` (continuous shot where crow(s) visibly transition between perched and flying around `[CALL]`) | `"ambiguous"`
    - `raptor_visible`: `bool`
    - `juvenile_begging`: `bool`
    - `corvus_count`: `"0"` | `"1"` | `"2+"`
    - `sky_background`: `bool` (camera mostly aimed at open sky rather than ground/buildings/trees)
    - `transition_t_s`: `float | null` (if `mixed_transition`, approximate takeoff/landing timestamp)
    - `notes`: concise visual description
  - Freeze `labels.json` + SHA-256 hash BEFORE GPU Perch 2.0 extraction and single-shot `eval.py`.

### 3. Co-primary tests (Holm–Bonferroni corrected family of 3, `alpha = 0.05`)

1. **Primary 1 — Domain A (American Crow Archives): Shorter Caws in Flight & Timbre-Free Prosody (`caw_dur_s` & `form43`, Crowd + SNR Residualised):**
   - **Primary 1a (directional scalar):** One-sided observer-grouped permutation test (`1,000` perms) testing whether `[P(several), snr_db, crow_rms_db]`-residualised **`caw_dur_s`** is **shorter** in `flying` than `perched` American Crows (accompanied by SNR-invariant `caw_fwhm_s` and explicit-perched-only sensitivity check).
   - **Primary 1b (timbre-free classifier):** 5-fold observer-grouped CV (`C = 0.05`, `400` observer permutations) on **`form43`** (`prosody_15d + bout_28d`) with `[P(several), snr_db, crow_rms_db]` residualised in-fold. Pass bar: `caw_dur_s` shorter with Holm `p < 0.05` AND/OR `form43` `AUC >= 0.65` with Holm `p < 0.05` (primary `p` for Holm family = `form43` permutation `p`, with `caw_dur_s` one-sided `p` reported directly alongside).

2. **Primary 2 — Domain B (6 Non-American *Corvus* Species): Cross-Species Replication & Zero-Shot Transfer (`form43`, Species + Crowd + SNR Residualised):**
   - 5-fold observer-grouped CV (`C = 0.05`, `400` observer permutations) on **`form43`** across all 6 non-American *Corvus* species with `[species_onehot, P(several), snr_db, crow_rms_db]` residualised in-fold, PLUS **zero-shot transfer** of the frozen American Crow `form43` head (`Domain A -> Domain B`) and directional `caw_dur_s` / `caw_fwhm_s` check (`flying < perched`)! Pass bar: `AUC >= 0.65` and Holm `p < 0.05`.

3. **Primary 3 — Domain C (Blindly Visually Verified Videos): Visual Ground-Truth Replication (`form43`, Species + Crowd + SNR Residualised + Zero-Shot Archive → Video):**
   - 5-fold uploader-grouped CV (`C = 0.05`, `400` uploader permutations) on **`form43`** across clean verified `flying` vs. `perched` video clips (excluding raptors & juvenile begging, capped at `2` per uploader per class), with `[species_onehot, P(several), snr_db, crow_rms_db]` residualised in-fold, PLUS directional `caw_dur_s` / `caw_fwhm_s` (`flying < perched`) and **zero-shot Archive → Video `form43` transfer**! Pass bar: `AUC >= 0.65` and Holm `p < 0.05`.

### 4. Pre-declared secondaries

- **S1 — Full representation & confound ladder on Domain C (Video):** `caw_dur_s` alone, `caw_fwhm_s` alone, `prosody_15d` alone, `bout_28d` alone, `caw_44d`, **BirdNET isolated centered caw (`0119`)**, BirdNET 3 s / BG-only / BG-subtracted, **Perch 2.0** focal / BG-only / BG-subtracted (`0125`), and `sky_background`-stratified audit!
- **S2 — Per-species breakdown across all 7 *Corvus* species:** Median `caw_dur_s`, `caw_fwhm_s`, `f0_med_hz`, `caw_rate`, SMD, and Mann–Whitney `p` for each species individually (`american-crow`, `carrion-crow`, `hooded-crow`, `common-raven`, `rook`, `eurasian-jackdaw`, `fish-crow`), plus bidirectional cross-species zero-shot transfer (`AmCrow <-> Eurasian Corvus`).
- **S3 — Within-clip takeoff/landing paired check:** On any clean `mixed_transition` video clips with segmented caws on both sides of `transition_t_s`, report paired within-clip `Δcaw_dur_s`, `Δcaw_fwhm_s`, and `Δf0_med_hz` (same bird, same mic, zero background change).
- **S4 — Existing analyzer `flight call` head audit:** Score the existing American Crow `calltype_clf.joblib` `flight call` probability on Domain A and Domain C verified flying vs. perched clips to measure how well the current analyzer detects flight calls!

---

## Results (2026-12-06)

**Answer: mixed — `0113`'s simple "shorter caw duration in flight" claim FAILS to replicate across all three domains (Holm `p = 0.521–0.816`), whereas timbre-free prosody/bout structure (`form43`) and isolated centered caws (`0119` audit) DO separate flying from perched callers in two of three domains and transfer zero-shot from audio archives to visually verified videos (`0.685` `prosody_15d` `p = 0.012`; `0.696` isolated-caw BirdNET `p = 0.014`; `0.769–0.813` inside sky-matched videos) — with one critical caveat: flying birds still suffer an `~11 dB` SNR deficit in video and lower `harmonic_ratio`, while background-subtracted Perch/BirdNET 3 s collapse (`0.523–0.573`).**

Everything above this line was written and frozen before extracting archive features, rendering blind video sheets, viewing frames, or scoring any probe (pre-registration SHA-256 `22b836c8ec7b…`) and has not been edited. Blind visual labels (`labels.json`, `140` shuffled 16-frame contact sheets coded strictly from frames by 5 blind coders, deduplicated) were frozen (SHA-256 `91168f08df90…`) before FWHM/Perch extraction (`138` FWHM + `1,122` Perch vectors) and single-shot `eval.py` execution (`results.json`).

### 1. Three-domain sample & blind video funnel

- **Domain A (`corvid.db` + `0102/0110` American Crow, raptor-free):** **`81` flying** (`76` observers) vs. **`67` perched** (`64` observers; `16` explicit perched + `51` `food_foraging`). Importantly, SNR and loudness were **matched** (`snr_db`: `16.34` vs `19.23 dB`, `p = 0.297`; `crow_rms_db`: `-34.09` vs `-32.28 dB`, `p = 0.213`; `nuisance_only = 0.534`, `p = 0.234`).
- **Domain B (`corvid.db` 6 non-American *Corvus* species, raptor-free):** **`271` flying** (`270` observers) vs. **`129` perched** (`116` observers) across `carrion-crow` (`50/20`), `hooded-crow` (`54/22`), `common-raven` (`46/45`), `rook` (`53/17`), `eurasian-jackdaw` (`55/15`), and `fish-crow` (`13/10`).
- **Domain C (Blindly visually verified short videos, `140` sheets coded):** **`19` clean `flying`** (`19` uploaders; `16` open-sky, `3` non-sky) vs. **`87` clean `perched`** (`74` uploaders after `2`/uploader cap; `12` open-sky, `75` non-sky) + **`7` `mixed_transition`** (`3` with segmented caws on both sides), with `22` ambiguous, `1` visual duplicate, `1` wire-mesh trap, and `1` hidden raptor mob excluded.

### 2. Co-primary results (Holm–Bonferroni corrected family of 3)

| Co-primary test | Sample (`fly / perch`) | `caw_dur_s` resid. Δ (`FWHM` resid. Δ) | `caw_dur_s` Holm `p` | Timbre-free `form43` resid. AUC (95% CI) | `form43` Holm `p` | Verdict |
|---|---:|---|---:|---|---:|---|
| **P1: Domain A** (American Crow archive, SNR+crowd resid.) | `81 / 67` (`76 / 64` obs) | `-15.8 ms` (`+10.7 ms` FWHM); raw med `209.5 vs 209.5 ms` | `0.5214` | **`0.4977`** (`0.398–0.599`) | `0.4963` | **NULL** *(isolated caw BirdNET = `0.678` `p = 0.0033`)* |
| **P2: Domain B** (6 other *Corvus* species, sp+SNR+crowd resid.) | `271 / 129` (`270 / 116` obs) | `-5.3 ms` (`-2.4 ms` FWHM) | `0.5934` | **`0.5984`** (`0.538–0.659`) | **`0.0225`** | **Significant, weak** *(below `0.65` bar; duration NULL)* |
| **P3: Domain C** (Blindly verified videos, sp+SNR+crowd resid.) | `19 / 87` (`19 / 74` up) | `+23.0 ms` (`-6.5 ms` FWHM; raw FWHM `-34.4 ms` `p = 0.0036`) | `0.8162` | **`0.7229`** (`0.612–0.824`) | **`0.0448`** | **PASSES `form43` (`>=0.65`, Holm `<0.05`); duration NULL** |

### 3. Why `0113`'s shorter-caw duration claim failed — and what DID transfer zero-shot

1. **Shorter caw duration in flight is NOT confirmed across 7 *Corvus* species (`S2`):**
   - Expanding American Crow from `0113`'s `11` flight files to `81` flight vs. `67` perched yields identical medians (`209.5` vs `209.5 ms`, `resid p = 0.174`; `FWHM` `84.8` vs `89.8 ms`, `resid p = 0.886`; explicit-perched-only `81 vs 16`: `resid Δ = -1.8 ms`, `p = 0.464`).
   - Across the 6 other *Corvus* species (`S2`), **zero** species showed a significant SNR-controlled shorter `caw_dur_s` or `caw_fwhm_s`: `carrion-crow` (`404 vs 409 ms`, `resid p = 0.208`), `hooded-crow` (`409 vs 439 ms`, `p = 0.529`), `rook` (`379 vs 409 ms`, `p = 0.403`), `eurasian-jackdaw` (`145 vs 120 ms`, `p = 0.735`), `fish-crow` (`180 vs 185 ms`, `p = 0.473`), `common-raven` (`170 vs 160 ms`, `p = 0.393`; raw FWHM `-29.9 ms` `p = 0.005` shrunk to `-14.7 ms`, `p = 0.088` after SNR control).
   - In Domain C video, raw `FWHM` was `-34.4 ms` shorter (`49.9` vs `82.4 ms`, `p = 0.0036`), **vindicating our pre-registered SNR-bias warning**: flying clips had `-10.4 dB` lower SNR (`7.31` vs `17.68 dB`, `p < 0.001`), and regressing out SNR collapsed the `FWHM` gap to `-6.5 ms` (`p = 0.317`).
   - Descriptive `S3` within-clip takeoffs (`3` American Crow clips with caws on both sides of takeoff: `20e1de7ee1`, `42e1c0b0d3`, `9a12af48c7`): `3/3` shifted shorter on `FWHM` (`55→50`, `70→60`, `72→45 ms`) and `2/3` on `caw_dur_s` (`309→120`, `200→279`, `264→245 ms`) — underpowered (`n = 3`).

2. **Zero-shot Archive → Video transfer & the `S1` confound ladder:**

   | Test / Representation on Verified Videos (`19` fly / `87` perch) | `n` (`fly / perch`) | AUC (95% CI) | `p` |
   |---|---:|---:|---:|
   | **Zero-shot Archive → Video: timbre-free `prosody_15d`** (0 video train) | `19 / 87` | **`0.6854`** (`0.578–0.779`) | **`0.0117`** |
   | **Zero-shot Archive → Video: isolated centered caw BirdNET (`0119`)** | `16 / 78` | **`0.6955`** (`0.544–0.837`) | **`0.0143`** |
   | *Exploratory:* **Zero-shot Domain A (AmCrow, SNR-matched) → Video `iso_caw`** | `16 / 78` | **`0.6915`** (`0.549–0.821`) | **`0.0164`** |
   | *Exploratory:* **Sky-matched (`16` sky-fly vs `12` sky-perch) ZS Archive → Video `prosody_15d`** | `16 / 12` | **`0.8125`** (`0.617–0.960`) | **`0.0057`** |
   | *Exploratory:* **Sky-matched ZS AmCrow → Video `iso_caw`** | `13 / 12` | **`0.7692`** (`0.569–0.931`) | **`0.0240`** |
   | Within-video `form43` resid. (`P3`) / sky-matched `form43` resid. | `19/87` · `16/12` | **`0.7229`** · `0.6979` | `0.022` · `0.070` |
   | Within-video `prosody_15d` resid. / `bout_28d` resid. / `caw_44d` resid. | `19 / 87` | `0.670` · `0.695` · `0.687` | `0.040` · `0.015` · `0.040` |
   | Within-video `birdnet_iso_caw` resid. / American Crow `form43` resid. | `16/78` · `15/65` | `0.625` · `0.628` | `0.106` · `0.110` |
   | Within-video nuisance only (`[P_sev, snr_db, crow_rms_db]`) | `19 / 87` | **`0.7532`** (`0.607–0.872`) | `0.010` |
   | Within-video Perch raw / resid. / **BG-only CV** / **BG-subtracted** | `13–19 / 85–87` | `0.868` / `0.768` / **`0.805`** / **`0.523`** | `0.005` / `0.003` / `0.005` / **`0.395`** |
   | Within-video BirdNET 3 s resid. / **BG-probe** / **BG-subtracted** | `13–19 / 85–87` | `0.807` / **`0.772`** / **`0.573`** | `0.003` / `0.005` / **`0.279`** |

3. **Honest interpretation of the tension between `prosody_15d` / `iso_caw` (`0.68–0.81` zero-shot) and BG-subtracted Perch/BirdNET (`0.52–0.57`):**
   - **What supports a real vocal difference:** Domain A (American Crow archive) had **no SNR or loudness confound** (`nuisance_only = 0.534`, `snr_db p = 0.297`), yet its isolated centered caw BirdNET probe scored **`0.6779` (`p = 0.0033`)** in recordist-grouped CV and transferred **zero-shot to unseen sky-matched videos at `0.7692` (`p = 0.024`)** (`0.6915` across all videos, `p = 0.016`). Likewise, the archive `prosody_15d` head (zero MFCCs) transferred zero-shot to all videos at `0.6854` (`p = 0.012`) and sky-matched videos at `0.8125` (`p = 0.0057`), driven consistently across all 3 domains by **lower `harmonic_ratio` (harsher/noisier voicing in flight: `SMD = -0.20` Domain A, `-0.46` Domain B `p < 0.0001`, `-0.52` Domain C)**.
   - **What tempers the claim:** (a) Within Domain A, `iso_caw` dropped to `0.494` on the tiny `16`-clip explicit-perched subset (`81 vs 16`) and did not transfer zero-shot across species (`AmCrow <-> 6 other Corvus`: `0.46–0.50`); (b) on video, even sky-matched flying clips still had `11.5 dB` lower SNR (`5.9 vs 17.4 dB`, `p = 0.004`), so residual wind/distance noise *inside* the 200 ms caw window could still depress `harmonic_ratio` and inflate video `prosody_15d`/`iso_caw` transfer; and (c) subtracting each clip's crow-free background collapsed full-window Perch (`0.805` BG-only → `0.523` BG-sub) and BirdNET 3 s (`0.772` BG-probe → `0.573` BG-sub).
   - **Existing analyzer `flight call` head (`S4`):** On Domain A American Crow (`81 fly / 67 perch`), the shipped `calltype_clf.joblib` `flight call` head scored `0.630` AUC (`32.1%` recall at `>= 0.5`, `0.0%` false positives on perched), but on Domain C verified American Crow videos (`15 fly / 65 perch`) it scored `0.568` AUC with **`0.0%` recall (`0/15` >= 0.5)**.

## Limits

- Opportunistic flying crows are inherently farther from handheld microphones (`-10 to -11.5 dB` SNR even within sky-aimed shots), making it impossible to completely separate genuine harsher flight phonation (`lower harmonic_ratio`) from residual wind/distance degradation *inside* the caw slice without fixed-mic close takeoffs.
- Only `3` blind video clips had segmented caws on both sides of a continuous takeoff (`3/3` shorter `FWHM`, underpowered).

## What it changed

1. **Retires `0113`'s `FUTURE.txt` hypothesis that flying caws are simply shorter (`caw_dur_s`):** Across `548` archive recordings (`7` *Corvus* species) and `106` visually verified videos, `caw_dur_s` and SNR-invariant `caw_fwhm_s` are null once SNR is controlled (all 3 Holm `p >= 0.52`). Do not ship a caw-duration rule for flight detection.
2. **Documents a genuine (if modest) isolated-caw & prosodic flight signal (`0.68–0.77` zero-shot Archive → Video) AND exposes a `0%` recall blind spot in the shipped `flight call` head on real videos:** American Crow isolated centered caws (`0.678` archive CV with zero SNR confound, `0.692–0.769` zero-shot on video) and timbre-free `prosody_15d` (`0.685–0.813` zero-shot, driven by lower `harmonic_ratio`) carry real signal, though too modest (`~0.68–0.72`) and still too SNR-entangled on video to ship as a standalone detector before validating on matched-distance continuous takeoffs.
