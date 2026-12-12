# 0125 — Does perched vs. flying vs. non-predator survive background controls, caller-flight transfer, and channel-blind prosody?

> **Pre-registration (written and frozen 2026-12-04 before any 0125 classifier, cross-transfer, background control, or posture-prosody statistic is computed).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything added after running `run.py` is labelled **exploratory**.

## Question

Across `0104`, `0112`, `0116`, `0117`, `0118`, and `0122`, taxonomic predator identity (`owl` vs. `hawk`, `eagle` vs. `hawk`) repeatedly fell to chance once posture and crowd size were controlled, while within-predator posture (`perched` vs. `flying`) replicated across video (`0104`: `0.857` BirdNET / `0.848` Perch; `0118`: `0.905` BirdMixIT), audio-only Macaulay checklists (`0116`: `0.811` BirdNET / `0.902` Perch), Eurasian → North American zero-shot transfer (`0117`: `0.854`), and `0122`'s underpowered fresh clips (`0.900` Perch zero-shot, `0.800` crowd-controlled BirdNET).

Before investing in 24/7 fixed raptor livestreams or researcher WAV outreach to power a fresh confirmatory test of the 3-way **perched predator vs. flying predator vs. non-predator** hypothesis, four foundational checks remain untested on data already cached under `data/experiments/`:

1. **Background / sky-vs-canopy acoustic leakage:** Every high posture score so far (`0.81–0.905`) comes from 3 s BirdNET or Perch embeddings. Do crow-free background windows (`corvid < 0.05, raptor < 0.05`) from the exact same `0104` hawk recordings already separate perched from flying, and does posture survive subtracting each recording's own background embedding?
2. **Caller locomotion vs. predator posture:** When a hawk is flying, the mobbing crows are usually flying too (`0113` already noted non-predator `flight_contact` caws are `-0.72 SD` shorter). Does the frozen `0104` `perched` vs. `flying` hawk probe transfer zero-shot to **non-predator perched (`roost`/`food`) vs. non-predator flying (`flight_contact`)** in `0110`'s sealed dataset?
3. **The 3-way adult-call triangle (`perched_predator` vs. `flying_predator` vs. `non_predator_adult`):** `0110` pooled perched and flying raptors into one `raptor_mobbing` class. Once split by posture and controlled for crowd size (`0115` `crowgpt_b4` `P(several)`), do *both* `perched_predator` and `flying_predator` separate from adult non-predator contexts (including the hardest foils: `roost_gathering` for perched mobbing and `flight_contact` for flying mobbing, plus `0111`'s everyday recordings)?
4. **Channel-blind acoustic mechanism:** `caw_44d` (`0103`) and `bout_syntax_28d` (`0115`) were run exhaustively on `owl` vs. `hawk` (null), never on `perched` vs. `flying`. Does within-hawk posture live in channel-blind, MFCC-free caw prosody or bout cadence?

---

## Pre-declared protocol

All datasets, embeddings, window masks, crowd-count cuts, and caw/bout caches are reused unchanged from `0102`, `0104`, `0110`, `0111`, `0112`, `0115`, and `0116`. No new audio is scraped, no labels are re-coded, and `run.py` is executed once.

### Co-primary tests (Holm-Bonferroni corrected across the family of 4, `alpha = 0.05`)

1. **Primary 1 — Background-subtracted posture & crow-free background negative control (`0104` hawks, BirdNET 1024-d):**
   - **Subset:** `0104` clean North American hawk clips (`cap_per_channel(2)`, non-strict, matching `0104` / `0112` / `0118`) that have `>= 1` pure-crow window (`american_crow >= 0.25, other < 0.05, raptor < 0.05`) **and** `>= 1` crow-free background window (`corvid < 0.05, raptor < 0.05`) in `0112/windows` (`n = 21 perched / 15 flying`).
   - **Model:** `StandardScaler` + `LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")`, 5-fold `StratifiedGroupKFold` grouped by uploader channel, 400 channel permutations (seed 42).
   - **Primary statistic:** ROC-AUC on **background-subtracted pure-crow embeddings** (`mean(emb_pure_crow) - mean(emb_bg)`). Reported directly beside (a) raw `mean(emb_pure_crow)` and (b) **crow-free background-only** `mean(emb_bg)` on the exact same `21 / 15` clips.
   - **Decision rule:** Background-subtracted posture **passes** if `AUC >= 0.75` and Holm `perm_p < 0.05`. Separately, if `crow_free_bg` alone reaches `AUC >= 0.70` (`raw perm_p < 0.05`), environment/mic acoustics are declared a live confound inside 3 s BirdNET posture probes.

2. **Primary 2 — Zero-shot caller-locomotion cross-transfer (`0104` hawk posture probe → `0110` sealed non-predator `perched` vs. `flying`):**
   - **Frozen probe:** `StandardScaler` + `LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")` trained once on all `0104` clean NA hawk clips (`27 perched` vs. `21 flying`, BirdNET 1024-d pure-crow mean).
   - **Target set (zero-shot, disjoint from `0104`):** `0110` sealed non-archive events (`ok == True`, `mean_clean` present) contrasting **non-predator perched (`roost_gathering` + `food_foraging`, `69` events)** as positive (`1`) vs. **non-predator flying (`flight_contact`, `35` events)** as negative (`0`). Event score = mean of `decision_function` across recordings in that event (matching `0110`).
   - **Metric:** Event-level ROC-AUC, two-sided Mann-Whitney U `p`, and 1,000 observer-resampled bootstrap 95% CI.
   - **Decision rule:** If `AUC >= 0.70` and Holm `p < 0.05`, the hawk posture probe transfers strongly to non-predator perched vs. flying (caller locomotion / open-sky confound confirmed). If `AUC < 0.65` or Holm `p >= 0.05`, generic caller flight does not explain the hawk posture axis. *(Also reported alongside: `food_foraging` (`22`) vs. `flight_contact` (`35`) alone, removing roost crowd size.)*

3. **Primary 3 — Crowd-residualized 3-way adult-call triangle (`perched_predator` vs. `flying_predator` vs. `non_predator_adult`, strict archive BirdNET 1024-d):**
   - **Dataset:** `0112` `ArchiveSet` strict zero-raptor (`pred_vocal == False`, `pred_vocal_checklist == False` from `0116`, recording `max(raptor) < 0.05`) pure-crow American Crow recordings (`american_crow >= 0.25, other < 0.05, raptor < 0.05`) in three adult-call classes (`begging` excluded from the primary so juvenile voice does not inflate `non_predator`):
     - `perched_predator`: `0116` `posture == "perched"` (`n = 31`: `19` owl + `12` hawk)
     - `flying_predator`: `0116` `posture == "flying"` (`n = 15`: `11` hawk + `4` owl)
     - `non_predator_adult`: `roost_gathering` (`18`) + `food_foraging` (`15`) + `flight_contact` (`8`) (`n = 41`)
   - **Crowd covariate:** Each recording's mean `0115` `crowgpt_b4` crowd probability `P(several)` across its pure-crow windows (computed via `0115/archive_window_splits.json`), regressed linearly out of every BirdNET dimension inside each training fold (`z = [1, mean_p_several]`).
   - **Model & primary metric:** 3-class macro One-vs-Rest ROC-AUC (`StandardScaler` + `LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")`, 5-fold `StratifiedGroupKFold` grouped by recordist, 400 recordist-level label permutations, seed 42).
   - **Decision rule:** **Passes** if crowd-residualized 3-way macro OvR AUC `>= 0.70` and Holm `perm_p < 0.05`. All three pairwise crowd-residualized AUCs (`perched_pred` vs. `flying_pred`, `perched_pred` vs. `non_pred_adult`, `flying_pred` vs. `non_pred_adult`) and the crowd-only null are reported directly beside it so any weak leg of the triangle is exposed.

4. **Primary 4 — Channel-blind, MFCC-free single-caw prosody on `0104` within-hawk `perched` vs. `flying`:**
   - **Subset:** `0104` clean NA hawk clips (`cap_per_channel(2)`, non-strict) with `>= 1` segmented pure-crow caw in `0104/features.npz` (`n = 27 perched` [`478` caws] vs. `19 flying` [`262` caws]).
   - **Feature set (`prosody_15d`, zero MFCCs):** Recording-level mean of indices `0..14` of `0103`'s `caw_acoustic_44d` (`dur`, `attack_frac`, `peak_to_mean`, `f0_med`, `f0_iqr`, `f0_slope`, `voiced_frac`, `centroid_med`, `centroid_std`, `bandwidth`, `rolloff`, `flatness`, `zcr`, `harm_ratio`, `low_mid_ratio`).
   - **Model & metric:** `StandardScaler` + `LogisticRegression(C=0.1, solver="liblinear", class_weight="balanced")`, 5-fold `StratifiedGroupKFold` grouped by channel, 400 channel permutations (seed 42).
   - **Decision rule:** **Passes** if `AUC >= 0.70` and Holm `perm_p < 0.05`. Reported alongside strictly spectral-envelope-free `core_5d` (`dur, attack_frac, peak_to_mean, f0_med, f0_slope`), full `caw_44d`, inverse-recording-weighted per-caw AUC, and channel-bootstrapped standardized mean differences (`d`) for individual prosodic features.

### Pre-declared secondaries (outside the 4-test primary family)

- **S1 — Independent backbones (`Perch 2.0` 1536-d and `CrowGPT Dual-AR` block 4):** Re-run Primary 2 (`0104` → `0110` non-predator perched vs. flight) and Primary 3 (3-way archive triangle + all 3 pairs, raw and crowd-residualized) using `0112`'s cached `perch.npz` and `crowgpt.npz` embeddings.
- **S2 — Hardest non-predator foils & everyday calibration:**
  - Strict archive pairwise crowd-residualized BirdNET & Perch tests on the two hardest foils: (a) `perched_predator` (`31`) vs. `roost_gathering` (`18`), and (b) `flying_predator` (`15`) vs. `flight_contact` (`8` strict pure; plus `0102` `emb_clean` `24` `flight_contact` vs. `15` strict `flying_predator`, and `perched_predator` / `flying_predator` vs. `0102` `territorial_agonistic` + `rattle_social` + `food_foraging` + `roost_gathering` + `flight_contact`).
  - Zero-shot projection of **`0111`'s `800` ordinary/everyday American Crow archive recordings** (`seasonal.json`) and **`0110`'s `raptor_mobbing` (`67`) + `begging` (`33`)** onto the frozen `0104` hawk posture probe and the 3-way archive model, reporting median scores and class-assignment shares so we see where ordinary crow calling falls relative to `perched_predator` and `flying_predator`.
- **S3 — Deeper background & single-bird diagnostics:**
  - Strictly bird-free background windows (`corvid < 0.05, raptor < 0.05, other < 0.05`) on `0104` hawks (`15 perched / 11 flying`).
  - Zero-shot cross-apply: score the frozen `0104` pure-crow hawk posture probe directly on the crow-free background windows of `0104` hawks (out-of-fold by channel) — testing whether the exact decision boundary learned on crow windows fires on crow-free background.
  - Archive strict `perched_predator` (`18`) vs. `flying_predator` (`5`) background-only check (flagged underpowered at `n = 5`).
  - Single-bird-only restriction (`P(several) < 0.652` via `0115`'s `crowgpt_b4` cut) on Primary 3 (`perched_predator` `20` vs. `flying_predator` `8` vs. `non_predator_adult` `26`) and on `0104` hawks (`perched` vs. `flying`).
- **S4 — Channel-blind `0115` `bout_syntax_28d` on archive posture & 3-way:** Using `0115/bouts.json` (`28-d`, zero MFCCs/spectrum), evaluate `perched_predator` (`19`) vs. `flying_predator` (`8`) and the 3-way adult triangle (`19 / 8 / 23`), plus descriptive bout-cadence shifts (`bout_len_mean`, `ici_median`, `caw_dur_s`, `f0_med_hz`).

---

## Results (2026-12-04)

Everything above this line was frozen before `run.py` ran (pre-registration SHA-256 `b304966bc566…`) and has not been edited. `run.py` ran once after fixing one data-loading bug (`202` crow-free `None` entries in `0111`'s `seasonal.json`, retaining `598` non-null everyday recordings) before any statistic was computed (`results.json`).

### 1. Co-primary summary (family of 4, Holm-Bonferroni corrected)

| Co-primary test | Scope | Observed | Raw `p` | Holm `p` | Pre-declared bar | Verdict |
|---|---|---:|---:|---:|---|---|
| **P1:** Background-subtracted `0104` hawk posture (`pure - bg`, BirdNET) | `21 / 15` (`35` ch) | **0.7016** | `0.0574` | `0.1722` | `>= 0.75` & Holm `< 0.05` | **FAIL** *(and `crow_probe -> bg` hits `0.762`, `p = 0.0085`!)* |
| **P2:** Zero-shot `0104` hawk probe → `0110` non-predator perched (`roost+food`) vs. `flight_contact` | `69 / 35` (`89` obs) | **0.5507** (`0.44–0.67`) | `0.4013` | `0.4013` | `>= 0.70` = flight confound | **NULL** *(generic crow flight does not explain hawk probe)* |
| **P3:** Crowd-residualised archive 3-way adult triangle (`perched_pred / flying_pred / non_pred_adult`, BirdNET) | `31 / 15 / 41` (`70` rec) | **0.6722** | `0.0100` | **`0.0400`** | `>= 0.70` & Holm `< 0.05` | **SIGNIFICANT, below `0.70` bar** *(Perch `0.756`, CrowGPT `0.710`, both `p = 0.0025`)* |
| **P4:** Channel-blind `prosody_15d` (zero MFCCs) on `0104` hawks | `27 / 19` (`45` ch, `740` caws) | **0.6238** | `0.1147` | `0.2294` | `>= 0.70` & Holm `< 0.05` | **NULL** |

---

### 2. Primary 1 + S3 — The `0104` handheld-video background leak

On the `36` `0104` hawk clips (`21 perched / 15 flying`, `35` channels) that contain both pure-crow windows and crow-free background windows (`corvid < 0.05, raptor < 0.05`):

| Feature / probe (`0104` hawks, BirdNET 1024-d, channel-grouped) | `n` (`P / F`) | AUC | `p` | Reading |
|---|---:|---:|---:|---|
| Matched pure-crow windows (`mean(pure_crow)`) | `21 / 15` | **0.7746** | `0.0175` | Baseline on clips that have background windows |
| **Crow-free background windows ONLY (`mean(bg)`)** | `21 / 15` | **0.6762** | `0.0823` | Borderline alone (`silent` `other < 0.05`: `0.618`, `p = 0.202`, `n = 15/11`) |
| **Pure-crow probe scored OOF on crow-free BG windows** | `21 / 15` | **0.7619** (`0.59–0.90`) | **`0.0085`** | **Smoking gun:** pure-crow posture hyperplane fires on crow-free background |
| **Crow-free BG probe scored OOF on pure-crow windows** | `21 / 15` | **0.7587** (`0.59–0.91`) | **`0.0093`** | Symmetric: background hyperplane transfers straight to pure-crow windows |
| **PRIMARY 1: Background-subtracted (`pure_crow - bg`)** | `21 / 15` | **0.7016** | `0.0574` (Holm `0.172`) | Residual direction stays positive (`-0.073` drop), misses pre-declared `0.75` bar |
| `0104` all `48` hawks crowd-residualised (`crowgpt_b4` `P(several)`) | `27 / 21` | **0.8466** | `0.0050` | Crowd size does not explain `0104` (only environment/background does) |
| `0104` restricted to single-bird windows (`P(several) < 0.652`) | `20 / 20` | **0.6925** | `0.0524` | Weakens when multi-bird windows are removed |
| Archive strict `perched_pred` vs. `flying_pred` BG-only (`S3`) | `18 / 5` | `0.4667` | `0.6110` | Chance on archive audio, though severely underpowered at `n = 5` flying |

**Why this matters:** In `0104` handheld videos, the exact linear boundary learned on pure-crow BirdNET windows separates perched from flying hawks at **`0.762` (`p = 0.0085`) on windows with zero crows in them**, and a probe trained purely on crow-free background separates pure-crow windows at **`0.759` (`p = 0.0093`)**. Filming a perched hawk in canopy vs. a soaring hawk against open sky bakes environment/distance acoustics straight into 3 s BirdNET embeddings. Background subtraction (`0.702`, `p = 0.057`) suggests *some* vocal signal may sit underneath, but handheld videos cannot isolate it cleanly.

---

### 3. Primary 2 + S1 — Zero-shot caller-flight cross-transfer (`0104` → `0110`)

Scoring the frozen `0104` within-hawk `perched` vs. `flying` probes (`27 / 21`) zero-shot on `0110`'s sealed non-archive events (`ok`, raptor-free clean crow windows):

| Target contrast in `0110` (event-level, observer bootstrap) | `n` (`pos / neg`) | BirdNET AUC (`95% CI`, `mw_p`) | Perch 2.0 AUC (`95% CI`, `mw_p`) |
|---|---:|---|---|
| **PRIMARY 2: Non-predator perched (`roost+food`) vs. `flight_contact`** | `69 / 35` (`89` obs) | **0.5507** (`0.440–0.665`, `p = 0.401`) | **0.5449** (`0.407–0.675`, `p = 0.458`) |
| `food_foraging` only vs. `flight_contact` | `22 / 35` (`49` obs) | `0.6221` (`0.447–0.791`, `p = 0.125`) | `0.6390` (`0.454–0.810`, `p = 0.081`) |
| `roost_gathering` only vs. `flight_contact` | `47 / 35` (`74` obs) | `0.5173` (`0.392–0.635`, `p = 0.793`) | — |
| `raptor_mobbing` vs. `flight_contact` | `67 / 35` (`75` obs) | `0.5407` (`0.427–0.651`, `p = 0.503`) | — |

The frozen `0104` hawk posture probe does **not** simply read generic crow flight (`0.551` BirdNET, `0.545` Perch). On `0111`'s `598` everyday recordings, the frozen `0104` hawk probe gives `median logit = +0.780` (`64.6%` on the "perched" side) — right next to `food_foraging` (`+1.051`), while `begging` sits highest (`+1.991`, `87.9%` perched-side) and `flight_contact` sits lowest (`-0.300`).

---

### 4. Primary 3 + S1/S2/S4 — The 3-way adult-call triangle exposes an asymmetric break

Across strict zero-raptor, pure-crow archive recordings (`31` `perched_predator`, `15` `flying_predator`, `41` `non_predator_adult` [`18` roost + `15` food + `8` flight], `70` recordists), every pairwise and 3-way test is evaluated **with `0115`'s `crowgpt_b4` `P(several)` regressed out inside each fold**:

| Representation (`n = 87`, `70` recordists; `bouts` `n = 50`, `44` rec) | 3-way Macro OvR (`p`) | `perched_pred` vs. `flying_pred` (`p`) | `perched_pred` vs. `non_pred_adult` (`p`) | `flying_pred` vs. `non_pred_adult` (`p`) |
|---|---:|---:|---:|---:|
| *Crowd-only null (`crowgpt_b4` `P(several)`)* | `0.5445` | `0.4925` | `0.5594` | `0.6000` |
| **PRIMARY 3: BirdNET (1024-d), crowd-resid** | **0.6722** (`0.010`, Holm `0.040`) | `0.6602` (`0.100`) | `0.6334` (`0.077`) | `0.6699` (`0.097`) |
| **S1: Perch 2.0 (1536-d), crowd-resid** | **0.7559** (`0.0025`) | **0.6968** (`0.035`) | **0.8159** (`0.0025`) | `0.6211` (`0.155`) |
| **S1: CrowGPT Dual-AR b4, crowd-resid** | **0.7099** (`0.0025`) | **0.7828** (`0.010`) | **0.6798** (`0.030`) | `0.6699` (`0.125`) |
| **S4: `bout_syntax_28d` (zero MFCCs), crowd-resid** | `0.6305` (`0.062`; raw `0.654`, `0.018`) | `0.5461` (`0.374`) | **0.8284** (`0.0025`; raw `0.872`) | `0.4348` (`0.616`) |
| S3: BirdNET restricted to single-bird windows (`20/8/26`) | `0.4126` (`0.875`; raw `0.478`) | `0.4625` (`0.554`) | `0.3038` (`0.923`) | `0.3077` (`0.910`) |

#### S2 — Hardest non-predator foils & 3-way projection onto `0110` and `0111`

| Hardest foil test (strict archive) | `n` (`pos / neg`) | Raw AUC (`p`) | Crowd-resid AUC (`p`) | Crowd-only null |
|---|---:|---:|---:|---:|
| **`perched_pred` vs. `roost_gathering` (Perch 2.0)** | `31 / 18` (`43` rec) | **0.8889** (`0.0050`) | **0.8047** (`0.0125`) | `0.6953` |
| `perched_pred` vs. `roost_gathering` (BirdNET) | `31 / 18` (`43` rec) | `0.7903` (`0.0224`) | `0.6756` (`0.0898`) | `0.6953` |
| **`flying_pred` vs. `flight_contact` (BirdNET)** | `15 / 8` (`21` rec) | `0.7667` (`0.0549`) | **`0.4167`** (`0.6484`) | **`0.8833`** |
| **`flying_pred` vs. `flight_contact` (Perch 2.0)** | `15 / 8` (`21` rec) | `0.7833` (`0.0499`) | **`0.3167`** (`0.9052`) | **`0.8833`** |
| `flying_pred` vs. `roost_gathering` (BirdNET) | `15 / 18` (`29` rec) | `0.8000` (`0.0100`) | `0.7778` (`0.0200`) | `0.6037` |
| `flying_pred` vs. `food_foraging` (BirdNET) | `15 / 15` (`27` rec) | `0.5956` (`0.2743`) | `0.3422` (`0.8728`) | `0.7511` |
| `perched_pred` vs. `food_foraging` (BirdNET) | `31 / 15` (`39` rec) | `0.5785` (`0.2943`) | `0.3527` (`0.8653`) | `0.8000` |
| Extended `0102` `emb_clean`: `flying_pred` vs. `flight_contact` *(unresid.)* | `20 / 16` (`31` rec) | `0.8250` (`0.0025`) | — | — |
| Extended `0102` `emb_clean`: `perched_pred` vs. 5 adult non-pred *(unresid.)* | `33 / 217` (`144` rec) | `0.7601` (`0.0025`) | — | — |
| Extended `0102` `emb_clean`: `flying_pred` vs. 5 adult non-pred *(unresid.)* | `20 / 217` (`137` rec) | `0.7592` (`0.0075`) | — | — |

Projecting the frozen 3-way archive BirdNET classifier onto **`0110` sealed events** and **`0111`'s `598` everyday recordings** shows the exact same asymmetry:

| Unseen set | `n` | Argmax `perched_pred` | Argmax `flying_pred` | Argmax `non_pred_adult` | Median `P(P / F / N)` |
|---|---:|---:|---:|---:|---|
| `0110` `roost_gathering` | 47 | **8.5%** | 21.3% | **70.2%** | `0.20 / 0.36 / 0.74` |
| `0110` `food_foraging` | 22 | **13.6%** | 13.6% | **72.7%** | `0.17 / 0.29 / 0.87` |
| `0110` `begging` | 33 | **12.1%** | 3.0% | **84.9%** | `0.08 / 0.11 / 0.99` |
| **`0110` `flight_contact`** | **35** | 20.0% | **51.4%** | 28.6% | `0.46 / 0.65 / 0.30` |
| `0110` `raptor_mobbing` | 67 | **38.8%** | **31.3%** | 29.9% | `0.54 / 0.49 / 0.34` |
| **`0111` everyday archive** | **598** | **27.1%** | **31.1%** | 41.8% | `0.37 / 0.49 / 0.48` |

**Look at what splits cleanly vs. what collapses:**
- **`perched_predator` is genuinely distinct from non-predator adult calling:** Perch 2.0 separates it at `0.816` (`p = 0.0025`) overall and **`0.805` (`p = 0.0125`) against `roost_gathering`** even after removing crowd size; **channel-blind `bout_syntax_28d` separates it at `0.828` (`p = 0.0025`, raw `0.872`)**; and it triggers low false positives on `0110` roosts (`8.5%`), food (`13.6%`), and begging (`12.1%`).
- **`flying_predator` does NOT cleanly separate from `non_predator_adult` (especially `flight_contact`) once crowd is controlled:** Across BirdNET, Perch, and CrowGPT, `flying_predator` vs. `non_predator_adult` sits at `0.62–0.67` (`p >= 0.097`), `bout_syntax_28d` sits at `0.435` (null), `flying_predator` vs. `flight_contact` collapses from `0.77–0.78` to **`0.417` BirdNET / `0.317` Perch** once crowd (`0.883` null) is regressed out, and **`51.4%` of unseen `0110` `flight_contact` events are classified as `flying_predator`**.

---

### 5. Primary 4 — Channel-blind single-caw prosody on `0104` hawks (`27` perched [`478` caws] vs. `19` flying [`262` caws])

| Feature set (`0104` hawks, channel-grouped CV) | Recording-mean AUC (`perm_p`) | Weighted per-caw AUC (`perm_p`) |
|---|---:|---:|
| **PRIMARY 4: `prosody_15d` (zero MFCCs)** | **0.6238** (`0.1147`, Holm `0.229`) | `0.6080` (`0.0673`) |
| `core_5d` (`dur, attack, peak/mean, f0_med, f0_slope`) | `0.6472` (`0.0823`) | — |
| Full `caw_44d` (includes 26 MFCC features) | `0.6452` (`0.0998`) | **`0.6724`** (`0.0125`; rec-mean `0.6901`) |

Only **two** individual features have channel-bootstrapped 95% CIs excluding zero (perched minus flying hawk):
- **`attack_frac`:** `d = -0.6358` (`95% CI: -1.039 to -0.105`; median `0.394` perched vs. `0.415` flying — sharper/earlier energy onset on perched hawks).
- **`duty_cycle`:** `d = +0.6161` (`95% CI: +0.130 to +1.140`; median `0.309` perched vs. `0.196` flying).
- `caw_dur_s` (`0.250 s` vs. `0.229 s`, `d = +0.214`, CI `[-0.32, +0.73]`) and `f0_med_hz` (`1341` vs. `1167 Hz`, `d = +0.207`, CI `[-0.35, +0.86]`) trend slightly longer/higher when perched but do not separate.

Notably, adding MFCCs (spectral tilt / distance / environment) is what lifts per-caw separation from non-significant (`0.608`, `p = 0.067`) to `0.672` (`p = 0.0125`) — echoing Primary 1's background-leakage finding.

---

## What it changed

1. **Handheld public video clips (`0104` / `0122`) are no longer clean evidence for a pure vocal `perched` vs. `flying` difference.** The `0104` pure-crow BirdNET probe fires at **`0.762` (`p = 0.0085`) on crow-free background windows** of held-out channels, and subtracting each clip's own background pulls posture down to `0.702` (`p = 0.057`, Holm `0.172`). Any future confirmatory test of `perched` vs. `flying` **must hold the microphone and habitat fixed** (24/7 fixed raptor perch/nest streams or controlled fixed-mic field stations) — not handheld sky-vs-canopy video.
2. **The 3-way hypothesis splits cleanly into one strong leg and one broken leg:**
   - **Strongest live signal:** **`perched_predator` (stationary mobbing) vs. `non_predator_adult`** — clears `0.816` (`p = 0.0025`) in Perch 2.0, beats `roost_gathering` at **`0.805` (`p = 0.0125`)** after crowd removal, and survives in **channel-blind, zero-MFCC `bout_syntax_28d` at `0.828` (`p = 0.0025`, raw `0.872`)**.
   - **Broken / unverified leg:** **`flying_predator` vs. `non_predator` (especially `flight_contact`)** — collapses once crowd size is removed (`0.417` BirdNET / `0.317` Perch vs. `0.883` crowd null), sits at chance in `bout_syntax_28d` (`0.435`), and absorbs **`51.4%`** of unseen `0110` `flight_contact` events and `31.1%` of `0111` everyday recordings.
3. **Concrete next step for the 3-way hypothesis:** Do **not** build a 3-class `perched / flying / non-predator` UI classifier on archive or handheld-video embeddings (it will mislabel half of ordinary crow flyovers as `flying_predator` and over-credit sky-vs-canopy background). Instead:
   - Use **24/7 fixed raptor nest/perch livestreams** (same fixed mic across `no predator`, `flying arrival/chase`, and `perched predator`) to test whether `perched_predator` vs. `flying_predator` and `flying_predator` vs. `non_predator` survive with **identical background acoustics**; and
   - Use **Perch 2.0 + `bout_syntax_28d` / `CrowGPT b4`** (not BirdNET alone) as the primary representations — `0125` showed Perch (`0.756` 3-way, `0.816` perched vs. non-pred) and CrowGPT b4 (`0.710` 3-way, `0.783` perched vs. flying) both substantially outperform BirdNET (`0.672`) on strict archive posture/context once crowd size is controlled.
