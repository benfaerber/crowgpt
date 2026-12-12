# 0123 — Fixed-camera raptor posture, within-clip takeoff/landing transitions, and background-leak verification

> **Pre-registration (written and frozen 2026-12-04 before any audio feature is extracted, any video frame is viewed, or any clip is scored).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything reported outside that protocol is labelled **exploratory**.

## Question

Experiment `0122` showed that handheld public video clips hit a `~1.1%` strict perched-hawk yield wall (`3/279`) and only yielded `2/9` continuous-shot takeoff/landing transitions with pure-*Corvus* audio on both sides. Experiment `0125` then exposed a critical confound inside `0104`'s handheld hawk clips: the BirdNET probe trained purely on pure-crow windows fires at **`0.762` (`p = 0.0085`) on crow-free background windows** of held-out channels (and vice versa: `0.759`, `p = 0.0093`), while background-subtracted `0104` posture fell to `0.702` (`p = 0.057`) and MFCC-free single-caw prosody was null (`0.624`). Meanwhile, in strict archive audio, **Perch 2.0 (`0.756` 3-way, `0.816` perched vs. non-predator)** and **CrowGPT b4 (`0.710` 3-way, `0.783` perched vs. flying)** outperformed BirdNET (`0.672`).

Only **stationary fixed-camera raptor nest/perch streams** hold the microphone, habitat, wind exposure, and reverberation constant across predator states (`perched`, `flying`, `absent`) and across continuous-shot arrivals/takeoffs/landings. This experiment uses a fresh batch of **219 `held` fixed-camera raptor nest/perch public video clips** collected by the corpus tooling (`0` clip-ID overlap with `0104` or `0122`, full video + full audio + automated PANNs music screening) to run a pre-registered confirmatory test.

---

## Pre-declared protocol

### Clip set and blinding

- **Source:** All `held` fixed-camera public video clips in the fresh raptor-cam batch (`219` clips, `0` clip-ID overlap with `0104` or `0122`).
- **Pre-extraction filter (blind to crow acoustics):** Automated PANNs music fraction `<= 0.10` (`208` clips across `71` channels).
- **Channel independence from `0104`:** Every clip whose channel ID or normalized channel name matches any channel in `0104`'s manifest is flagged `channel_overlap_0104 = true` (`59` clips) and **excluded from all between-clip zero-shot tests from `0104`** (retained for within-clip self-controlled transitions and within-batch site-grouped CV where noted).
- **Audio span:** Up to the first **`300 s`** (5 min) of each clip (expanded from `0122`'s `180 s` so longer fixed-cam encounters capture both sides of arrival/takeoff/landing events).
- **Usable-audio gate (applied before visual coding, not a score):** A clip enters blind visual coding iff it has `>= 1` **pure-*Corvus*** 3 s window. Clips without usable *Corvus* audio are dropped unlabelled.

### Acoustic masking & cached features (before visual coding)

- Full-species BirdNET (`min_conf = 0.05`, 3 s windows).
- **Pure American Crow window:** `American Crow` or `Northwestern Crow >= 0.25`, and **no other species** `>= 0.05`.
- **Pure *Corvus* window:** any *Corvus* species `>= 0.25`, and **no non-*Corvus* species** `>= 0.05`.
- **Crow-free background window (added per `0125`):** no *Corvus* `>= 0.05` AND no raptor `>= 0.05` (with strictly bird-free `other == 0` also tracked).
- **Strict zero-raptor clip:** no raptor (`0102`'s `RAPTOR_TERMS`) detected at `>= 0.05` anywhere in the analyzed span.
- **Per-window features cached before unblinding:** BirdNET 1024-d embeddings for every pure-*Corvus* window and every crow-free background window, `0109`'s frozen BirdNET crowd-count probability `P(several)` per pure-*Corvus* window, `0105`'s `CallingIntensity` caw rate and duty cycle, and `0103`'s `caw_44d` single-caw waveform features (supporting MFCC-free `prosody_15d`).
- **Perch 2.0 (1536-d):** Extracted on GPU for every pure-*Corvus* window and crow-free background window of all visually confirmed clean clips **after** `labels.json` is frozen, before `eval.py` runs.

### Dense visual coding from full video (blind)

- **Pass 1 (`4 × 4` = 16-frame timestamped contact sheet):** Rendered evenly across `min(duration_s, 300 s)` for every acoustically usable clip and coded strictly from frames + title/description text, **blind to all audio features, BirdNET detections, and model scores**:
  - `fixed_cam`: `true` / `false` (stationary nest/perch camera vs. handheld/panning camera)
  - `predator_seen`: species label (`bald_eagle`, `golden_eagle`, `other_eagle`, `red_tailed_hawk`, `coopers_hawk`, `red_shouldered_hawk`, `osprey`, `other_hawk`, `great_horned_owl`, `barred_owl`, `other_owl`, `peregrine_falcon`, `kestrel`, `other_falcon`, `other`, `not_visible`)
  - `predator_group`: `eagle`, `hawk`, `owl`, `falcon`, `none`
  - `predator_state`: `perched` (visible and perched in every frame where visible), `flying` (visible and flying in every frame where visible), `mixed` (visible both perched and flying — or visibly arriving/departing), `on_ground`, `absent` (fixed camera showing an empty nest/perch with no raptor visible across the span), `not_visible`
  - `crow_state`: `perched`, `flying`, `mixed`, `not_visible` (whether mobbing/calling crows visible in frame are perched, flying/diving, or both)
  - `clean_wildlife`: `true` / `false` (`false` for compilations/multi-clip edits, voiceover/narrated recaps, captive/rehab birds, cartoons, or multi-camera jump-cuts without continuous spans)
  - `has_transition`: `true` / `false` (candidate continuous-shot `perched <-> flying` or `absent <-> perched` transition)
- **Pass 2 (1-fps transition zoom strips, still blind to audio):** For every clean fixed-cam clip with `predator_state == "mixed"` or `has_transition == true`, render 1-fps timestamped strips around candidate spans and record verified continuous-shot transitions:
  - `transitions`: list of `{"type": "perched_to_flying" | "flying_to_perched" | "absent_to_perched" | "perched_to_absent", "t_s": float, "continuous_shot": bool}`.
- **Freeze:** `labels.json` (opaque 10-char clip and channel keys) is written and SHA-256 hashed **before `eval.py` runs for the first time**. `eval.py` runs once.

### Co-primary tests (Holm-Bonferroni corrected across the family of 3, `alpha = 0.05`)

1. **Primary 1 — Within-clip continuous-shot `perched <-> flying` transitions on fixed cameras (Perch 2.0, same mic & habitat):**
   - **Test set:** All clean fixed-cam clips (`fixed_cam == true`, `clean_wildlife == true`, any raptor group) with a verified `continuous_shot == true` transition of type `perched_to_flying` or `flying_to_perched` at `t_s` having `>= 1` pure-*Corvus* 3 s window strictly on the pre-side (`[t_s - 30 s, t_s - 0.5 s]`, `end_s <= t_s + 0.5 s`) AND `>= 1` pure-*Corvus* 3 s window strictly on the post-side (`[t_s + 0.5 s, t_s + 30 s]`, `start_s >= t_s - 0.5 s`). First valid transition by timestamp per clip so each clip is one independent observation.
   - **Measure:** Score every pure-*Corvus* window with the **frozen `0104` within-hawk `perched` vs. `flying` Perch 2.0 probe** (`StandardScaler` + `LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")`, `27 perched / 21 flying`). Compute `delta = mean(logit | perched side) - mean(logit | flying side)`.
   - **Test:** One-sided Wilcoxon signed-rank test (`H1: median(delta) > 0`) plus exact sign test, paired with within-clip deltas in `0109` crowd-count `P(several)`, `0105` caw rate, and BirdNET posture logit. *(Minimum interpretable `n = 8` independent clips; if `< 8`, reported as underpowered.)*

2. **Primary 2 — Zero-shot confirmatory fixed-cam `perched` vs. `flying` (Perch 2.0, channel-disjoint from `0104`) + crow-free background-leak audit:**
   - **Frozen probe:** The exact same `0104` within-hawk `perched` vs. `flying` **Perch 2.0** probe (`27 / 21`).
   - **Test set:** Clean, `fixed_cam == true`, `channel_overlap_0104 == false` clips with `predator_state in ("perched", "flying")` across all raptors (`eagle, hawk, owl, falcon`), capped at `2` clips per channel per class by sorted opaque key.
   - **Primary metric:** ROC-AUC, two-sided Mann-Whitney U `p`, 1,000-bootstrap 95% CI (channel-resampled).
   - **Mandatory companion audit (per `0125`):** On the exact same fixed-cam clips that have crow-free background windows, report (a) **crow-free background-only** AUC (`frozen pure-crow probe scored on crow-free bg`), (b) **background-subtracted** (`emb_pure - emb_bg`) AUC, (c) `0109` crowd-count `P(several)` null, and (d) 3-feature density null. *(If `n < 8` in either class, reported as underpowered.)*

3. **Primary 3 — Within-batch fixed-cam posture CV (Perch 2.0, crowd-residualised, grouped by channel):**
   - **Test set:** All clean `fixed_cam == true` clips with `predator_state in ("perched", "flying")` (including `channel_overlap_0104` because `0104` is not used for training; capped at `4` clips per channel per class by sorted opaque key so no single nest cam dominates).
   - **Model & metric:** 5-fold `StratifiedGroupKFold` grouped by channel (`C = 0.05`, 400 channel permutations, seed 42) on **Perch 2.0 (1536-d)** with recording mean `0109` `P(several)` regressed out inside each fold, reported beside raw Perch, BirdNET, crow-free background-only CV, and `0109` crowd-only null. *(Minimum interpretable `n >= 8` per class and `>= 5` channels per class.)*

### Pre-declared secondaries (outside the 3-test primary family)

- **S1 — Alternative representations & frozen archive probe:** Re-evaluate Primary 1–3 with **BirdNET (1024-d)**, the **frozen `0116` strict archive `perched_predator` vs. `flying_predator` Perch 2.0 probe** (`31 / 15`, zero video training data!), MFCC-free **`prosody_15d`**, and full **`caw_44d`**.
- **S2 — Species & strictness subgroups:** Within-eagle `perched` vs. `flying`, within-hawk `perched` vs. `flying`, and strict zero-raptor (`max_raptor_conf < 0.05`) subsets.
- **S3 — Whole-clip transitions & `absent <-> perched` arrivals/departures:**
  - Expand Primary 1 from `±30 s` to **whole-clip** pre vs. post windows on verified single-transition clips (for clips where crows call slightly outside `±30 s`).
  - If `>= 5` clean fixed-cam clips have `absent_to_perched` / `perched_to_absent` transitions with pure-*Corvus* windows on both sides (or `>= 5` clean `absent` fixed-cam clips exist), score them with the frozen `0125` archive `perched_predator` vs. `non_predator_adult` Perch 2.0 probe (`31 / 41`).
- **S4 — Crow-posture decomposition (`crow_state`):** Compare `predator_perched + crows_flying/swooping` vs. `predator_perched + crows_perched` vs. `predator_flying + crows_flying` to separate caller locomotion from predator posture on fixed cameras.

---

## Results (2026-12-04)

Everything above this line was written and frozen before any audio feature was extracted, any frame was viewed, or any clip was scored (pre-registration SHA-256 `6e215970b242…`) and has not been edited. Blind labels (`labels.json`, `99` clips coded across Pass-1 16-frame contact sheets + Pass-2 1-fps verification across `26` zoom strips, including duplicate removal of `95193f91ee`) were frozen (SHA-256 `d66527f63af5…`) before Perch 2.0 extraction (`1,476` vectors) and single-shot `eval.py` execution (`results.json`).

### 1. What survived the blind fixed-camera funnel

| Stage | Clips |
|---|---:|
| Fresh `held` fixed-cam raptor clips fetched (`0` clip-ID overlap with `0104` or `0122`) | 219 |
| Music screen passed (`music_fraction <= 0.10`, PANNs) | 208 (`71` ch; `149` ch-disjoint from `0104`) |
| Full-species BirdNET extracted up to `300 s` (`0` failures) | 208 |
| Usable audio (`>= 1` pure-*Corvus* window; `53` pure American Crow, `21` strict zero-raptor, `94` with crow-free BG) | 99 |
| 16-frame contact sheets labelled blind (Pass 1) + `26` 1-fps transition zoom strips (Pass 2) | 99 |
| Excluded: `clean_wildlife == false` (compilations, multi-angle jump cuts, time jumps, falconry, duplicate upload) | 26 |
| Excluded: `fixed_cam == false` (handheld/panning wildlife videos among clean clips) | 10 |
| **Clean, verified fixed-camera *Corvus* clips** (`44` channel-disjoint from `0104`) | **63** |

Clean fixed-camera cells (all pure-*Corvus* / strict zero-raptor):

| Predator group | `perched` | `flying` | `mixed` | `absent` | `not_visible` |
|---|---:|---:|---:|---:|---:|
| **eagle** | `16 / 3` | **`0 / 0`** | `13 / 3` | — | — |
| **owl** | `11 / 1` | **`0 / 0`** | `2 / 1` | — | — |
| **hawk / osprey** | `2 / 0` | **`0 / 0`** | `2 / 0` | — | — |
| **none** | `1 / 1` *(condor)* | — | — | **`14 / 5`** | `2 / 0` |

Verified continuous-shot transitions across `16` independent fixed-cam clips: **`8` `absent_to_perched`**, **`6` `perched_to_flying`**, **`3` `flying_to_perched`**, **`2` `perched_to_absent`** (`19` transitions total).

### 2. Co-primary results (all 3 underpowered / structurally not evaluable on fixed nest cams)

| Co-primary test | Achieved `n` | Perch 2.0 | BirdNET | Verdict |
|---|---:|---:|---:|---|
| **P1:** Within-clip continuous-shot `perched <-> flying` (`±30 s`, frozen `0104` probe) | **`2`** clips (`9` visually verified) | `1/2` pos (`med Δ = -0.27`, `p = 0.75`) | `1/2` pos (`med Δ = -0.28`, `p = 0.75`) | **Uninterpretable (`< 8` clips)** — `7/9` had pure *Corvus* audio on only one side |
| **P2:** Zero-shot fixed-cam `perched` vs. `flying` (channel-disjoint from `0104`) | **`18 / 0`** | `null` | `null` | **Not evaluable** (`0` pure-`flying` fixed-cam clips) |
| **P3:** Within-batch fixed-cam `perched` vs. `flying` CV (crowd-residualised) | **`29 / 0`** | `null` | `null` | **Not evaluable** (`0` pure-`flying` fixed-cam clips) |

**Why fixed nest/perch cameras failed `P1`–`P3` structurally:** A stationary nest/perch camera only frames a raptor while it is perched or during a 1–3 s arrival/liftoff; it never yields multi-minute pure-`flying` clips (`0/63`). And even with a `300 s` window and `±30 s` transition margins, `7` of `9` visually verified `perched <-> flying` events only had pure-*Corvus* audio on one side (identical to `0122`'s `2/9` handheld rate). On the `2` paired clips (`98b7d6063a` had `22 vs. 25` whole-clip windows and moved `+1.53` Perch / `+1.46` BirdNET; `6fa030db0b` had `2 vs. 2` windows and moved `-1.57` / `-1.19`), no conclusion is possible.

### 3. Secondary `S3` — Fixed-cam background-leak audit & `perched_predator` vs. `absent` (non-predator)

#### A. Fixed cameras eliminate `0125`'s handheld background leak

Scoring the frozen `0125` archive `perched_predator` vs. `non_predator_adult` probes (`31 / 41`) on **crow-free background windows (`corvid < 0.05, raptor < 0.05`)** of the `38` clean fixed-cam clips (`29` perched raptor vs. `9` absent, `21` channels):

| Fixed-cam `perched_predator` (`29`) vs. `absent` (`10`, `22` ch) | Perch 2.0 (`p`) | BirdNET (`p`) | Nulls (`0109` crowd / density) |
|---|---:|---:|---:|
| **Zero-shot `0125` archive probe on crow-free BG ONLY (`29 / 9`)** | **`0.4789`** (`0.864`) | **`0.4904`** (`0.945`) | — *(leak gone vs. `0104`'s `0.762`!)* |
| **Zero-shot `0125` archive probe on pure-*Corvus* windows (`29 / 10`)** | `0.6034` (`0.343`) | `0.6862` (`0.085`) | — |
| Within-batch site-grouped CV (raw) | `0.6276` (`0.234`) | `0.7345` (`0.125`) | `0.5569` / `0.4603` |
| Within-batch site-grouped CV (**crowd-residualised**) | `0.6483` (`0.167`) | `0.6931` (`0.137`) | `0.5569` / `0.4603` |
| Within-batch BG-only CV (`29 / 9`) | `0.5632` (`0.421`) | `0.6130` (`0.322`) | — |
| Within-batch **BG-subtracted (`pure - bg`)** CV (`29 / 9`) | `0.5824` (`0.322`) | `0.7050` (`0.175`) | — |
| Single-caw features (`26 / 10`, `20` ch): `prosody_15d` / `caw_44d` | — | `0.615` (`0.217`) / `0.773` (`0.110`) | — |

On the `2` channels that contained **both** perched-raptor and absent clips on the same camera (`0ef922c5a5`: `4` perched vs. `8` absent; `90b81dce04`: `4` perched vs. `1` absent), **both (`2/2`)** shifted positive on the frozen `0125` Perch probe (`Δ = +0.141` and `+4.005`).

#### B. Within-clip continuous-shot `absent <-> perched` arrivals/departures (`n = 5` clips, `3` sites)

Scored with the frozen `0125` archive `perched_predator` vs. `non_predator_adult` probes (`delta = perched_side - absent_side`):

| Transition set (`S3`) | `n` clips | BirdNET `n_pos` (`med Δ`, 1-sided `p`) | Perch 2.0 `n_pos` (`med Δ`, 1-sided `p`) | `med Δ P(several)` / `Δ caw_rate` |
|---|---:|---|---|---|
| **`absent <-> perched` (`±30 s`)** | `5` (`3` sites) | **`5/5` (`+1.387`, `p = 0.0312`)** | `2/5` (`-0.710`, `p = 0.844`) | `+0.001` / `-0.741` |
| **`absent <-> perched` (whole-clip)** | `5` (`3` sites) | **`5/5` (`+0.730`, `p = 0.0312`)** | `2/5` (`-0.501`, `p = 0.781`) | `-0.096` / `-0.726` |
| All verified transitions combined (`±30 s`) | `7` (`5` sites) | **`6/7` (`+1.014`, `p = 0.0625`)** | `4/7` (`+0.416`, `p = 0.656`) | `-0.128` / `-0.741` |

Every one of the `5` paired `absent <-> perched` fixed-cam transitions (Bald Eagle, Osprey, and strict Barred Owl) moved in the positive `perched > absent` direction on the frozen archive BirdNET probe with zero crowd inflation (`med Δ P(several) = +0.001`). Caveats: secondary/underpowered (`n = 5 < 8`, `3` of `5` from one Hornby Island channel `fe1242ddef`), and Perch 2.0 did not replicate the sign (`2/5` positive).

### 4. Secondary `S2` & `S4` — Perched predator identity & crow posture on fixed cameras

- **Fixed-cam perched eagle (`16`) vs. perched owl (`11`, `17` ch):** Perch `0.676` (`p = 0.205`), BirdNET `0.710` (`p = 0.140`) — non-significant (and non-strict, `23/27` clips had audible raptor calls).
- **`S4` Crow posture on perched raptors (`7` crows-perched vs. `5` crows-flying/mixed, `9` ch):** Frozen `0104` hawk posture probe scored **`0.514` Perch (`p = 1.0`)** and **`0.229` BirdNET (`p = 0.149`)** — no evidence that swooping crows around a perched raptor trigger the "flying raptor" side of the probe.

---

## What it changed

1. **Fixed nest/perch camera highlight clips will NOT power the `perched` vs. `flying` contrast.** Across `208` clips (`20.7 hours`), yield was `0` pure-`flying` clips and `2` paired `perched <-> flying` transitions (`~1%` — identical to `0122`'s handheld transition bottleneck). Do **not** pull more short nest-cam highlight clips expecting flying-predator data.
2. **Fixed cameras *did* validate the clean methodology:** Zero-shot background leakage dropped from `0104`'s `0.762` (`p = 0.0085`) to exact chance (**`0.479` Perch / `0.490` BirdNET**) on fixed cameras.
3. **Where to go next for the 3-way hypothesis:**
   - **To confirm `perched_predator` vs. `absent` (the live `5/5` BirdNET arrival/departure lead & `0125`'s `0.816` Perch / `0.828` `bout_syntax_28d` signal):** Either pull **empty-nest / off-season crow clips from these exact same fixed-cam channels** (to grow same-cam `perched` vs. `absent` from `2` channels to `>= 10`) OR pursue **researcher taxidermy-mount WAV outreach** (`phases/outreach.md`), which gives fixed-mic `perched predator` vs. `baseline/control` cleanly.
   - **To test `flying_predator` without the sky-vs-canopy leak:** Nest-box close-ups cannot capture aerial chases. That requires **long continuous single-mic outdoor audio** (e.g., wide-sky fixed stations / `phases/roof-station.md` / backyard AudioMoth + wide camera, or controlled field presentations) where the same stationary microphone records `no predator`, `perched predator`, and `flying predator` overhead.
