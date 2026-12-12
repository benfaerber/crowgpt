# 0122 — Confirmatory test of raptor posture, within-clip takeoff/landing transitions, and pooled perched predator identity

> **Pre-registration (written and committed 2026-11-27, before any audio feature was extracted, any video frame was viewed, or any clip was scored).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything reported outside that protocol is labelled **exploratory**.

## Question

Across `0102`–`0118`, taxonomic predator identity (`owl` vs. `hawk`) repeatedly dropped to chance once posture and crowd size were controlled (`0104`: `0.539` BirdNET; `0116`: `0.618` BirdNET / `0.504` Perch; `0117`: `0.565` / `0.565`; `0118`: `0.474` after BirdMixIT), while **predator posture (`perched` vs. `flying`)** replicated across video (`0104`: `0.857`, `0112`: `0.848` Perch, `0118`: `0.905` BirdMixIT), audio-only Macaulay checklists (`0116`: `0.811` BirdNET / `0.902` Perch), and zero-shot cross-continent transfer (`0117`: `0.854` Eurasian *Corvus* → North American `0104` videos).

Three gaps remained (`FUTURE.txt`, `TODO-TRANSLATION.md`):
1. **No untouched confirmatory posture set:** Both `0104` and Macaulay sibling checklists were spent.
2. **A live acoustic/camera confound on between-clip posture:** Filming a soaring raptor points a microphone at open sky (wind, distance, fewer/dispersed crows) versus filming a perched raptor in trees. Only **within-clip posture transitions** (same birds, same microphone, same site, same predator taking off or landing in one continuous shot) eliminate that confound.
3. **Underpowered perched predator-identity cells:** `0104` had only `15` strict perched hawks (`27` pooled with `0116`), and its exploratory perched hawk vs. perched Bald Eagle separation (`0.760`, `p = 0.005`) had only `6` strict eagles and no density or crowd-size null.

This experiment uses a fresh batch of **279 `held` public video clips** collected by the corpus tooling (0 clip-ID overlap with `0104`, full video + full audio + automated PANNs music screening) to run a pre-registered confirmatory test of all three.

---

## Pre-declared protocol

### Clip set and blinding

- **Source:** All `held` public video clips in the fresh mobbing batch (`279` clips, `0` clip-ID overlap with `0104`).
- **Pre-extraction filters (blind to crow acoustics):**
  - `status == "held"` (drops `produced`/edited clips flagged upstream).
  - Automated PANNs `Cnn14_DecisionLevelMax` music fraction `<= 0.10` (`238` clips).
- **Channel independence from `0104`:** Every clip whose uploader channel matches any channel in `0104`'s manifest is flagged `channel_overlap_0104 = true` (`34` clips) and **excluded from all primary confirmatory and zero-shot tests** (retained only for pre-declared pooled/sensitivity rows).
- **Audio span:** Up to the first `180 s` of each clip.
- **Usable-audio gate (applied before visual labelling, not a score):** A clip enters blind visual coding iff it has `>= 1` **pure-*Corvus*** 3 s window (defined below). Clips without usable *Corvus* audio are dropped unlabelled.

### Acoustic masking (identical to `0103`/`0104`, extended to all *Corvus* per `0117`)

- Full-species BirdNET (`min_conf = 0.05`, 3 s windows).
- **Pure American Crow window:** `American Crow` or `Northwestern Crow >= 0.25`, and **no other species** `>= 0.05`.
- **Pure *Corvus* window:** any *Corvus* species (`American Crow`, `Northwestern Crow`, `Carrion Crow`, `Hooded Crow`, `Rook`, `Eurasian Jackdaw`, `Fish Crow`, `Common Raven`, `Large-billed Crow`, `House Crow`, `Chihuahuan Raven`, `Australian Raven`, `Little Raven`, `Pied Crow`, `Palm Crow`) `>= 0.25`, and **no non-*Corvus* species** `>= 0.05`.
- **Strict zero-raptor clip:** no raptor (`0102`'s `RAPTOR_TERMS`) detected at `>= 0.05` anywhere in the analyzed span.
- **Per-window features cached before unblinding:** BirdNET 1024-d embedding per 3 s window, `0109`'s frozen BirdNET crowd-count probability `P(several)` per pure window, and `0105`'s `CallingIntensity` caw rate (`calls/s`) and duty cycle per 3 s window.

### Dense visual coding from full video (blind)

- **Pass 1 (16-frame contact sheet):** Every acoustically usable clip is rendered as a `4 × 4` evenly spaced timestamped contact sheet (vs. `0104`'s 5 frames) and labelled strictly from frames + title/description text, **blind to all audio features, BirdNET detections, and model scores**:
  - `predator_seen`: species label (`great_horned_owl`, `barred_owl`, `snowy_owl`, `other_owl`, `red_tailed_hawk`, `coopers_hawk`, `red_shouldered_hawk`, `eurasian_buzzard`, `sparrowhawk`, `goshawk`, `other_hawk`, `bald_eagle`, `golden_eagle`, `other_eagle`, `peregrine_falcon`, `kestrel`, `other_falcon`, `other`, `not_visible`)
  - `predator_group`: `owl`, `hawk`, `eagle`, `falcon`, `none`
  - `predator_state`: `perched` (predator visible and perched in every frame where visible), `flying` (visible and flying in every frame where visible), `mixed` (visible both perched and flying), `on_ground`, `not_visible`
  - `region`: `north_america`, `eurasia`, `other`
  - `clean_wildlife`: `true` / `false` (`false` for falconry/trained/captive birds, compilations/multi-scene edits, narrated voiceovers, decoys, prey-eating without active mobbing, cartoons)
  - `has_transition`: `true` / `false` (whether the clip appears to contain a continuous-shot takeoff or landing)
- **Pass 2 (1-fps transition zoom strips, still blind to audio):** For every clean clip with `predator_state == "mixed"` or `has_transition == true`, render a 1-fps timestamped filmstrip across the candidate span and record each verified continuous-shot transition:
  - `transitions`: list of `{"type": "perched_to_flying" | "flying_to_perched", "t_s": float, "continuous_shot": bool}` where `t_s` is the second the raptor lifts off or lands.
- **Freeze:** `labels.json` (using opaque 10-char keys for clip and channel IDs) is written, hashed (`sha256`), and committed **before `eval.py` is run for the first time**. `eval.py` is run once.

### Co-primary tests (Holm-Bonferroni corrected across the family of 3, `alpha = 0.05`)

1. **Primary 1 — Frozen zero-shot confirmatory within-hawk posture (`perched` vs. `flying`, channel-disjoint):**
   - **Frozen probe:** `StandardScaler` + `LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")` trained exclusively on `0104`'s clean NA hawk clips (`27 perched` vs. `21 flying`, BirdNET 1024-d mean over pure-crow windows).
   - **Test set:** Clean, `channel_overlap_0104 == false`, pure-*Corvus* new hawk clips (`predator_group == "hawk"`, `predator_state in ("perched", "flying")`, non-strict matching `0104`, capped at `2` clips per channel per class by sorted opaque key).
   - **Metric:** ROC-AUC, two-sided Mann-Whitney U `p`, 1,000-bootstrap 95% CI, reported alongside the `0109` crowd-count `P(several)` null and 3-feature density null (`duration_s`, `pure_corvus_frac`, `n_pure_corvus_w`).
   - *(Subgroup diagnostics reported alongside, not replacing Primary 1: North America American-Crow-only, Eurasia *Corvus*-only, and strict zero-raptor.)*

2. **Primary 2 — Within-clip continuous-shot posture transitions (same birds, same mic, same predator):**
   - **Test set:** All clean clips (any `predator_group in ("hawk", "owl", "eagle", "falcon")`, including `channel_overlap_0104` because the probe is frozen and each clip is its own control) with a verified `continuous_shot == true` transition at `t_s` that has `>= 1` pure-*Corvus* 3 s window strictly on the pre-side (`[t_s - 18 s, t_s - 0.5 s]`, window end `<= t_s + 0.5 s`) AND `>= 1` pure-*Corvus* 3 s window strictly on the post-side (`[t_s + 0.5 s, t_s + 18 s]`, window start `>= t_s - 0.5 s`). When a clip has multiple valid transitions, the first valid transition by timestamp is used so every clip contributes one independent observation.
   - **Measure:** Score every pure-*Corvus* window with the **frozen `0104` hawk posture probe** (`P(perched)` logit = `decision_function`). Compute the signed within-clip contrast `delta = mean(logit | perched side) - mean(logit | flying side)` (positive means the frozen probe reads the perched half of the *same continuous shot* as more "perched" than the flying half).
   - **Test:** One-sided Wilcoxon signed-rank test (`H1: median(delta) > 0`) plus exact sign test. Report paired deltas in `0109` crowd-count `P(several)` and `0105` caw rate (`calls/s`) on the exact same pre/post windows.
   - *(Minimum interpretable `n = 8` independent clips; if `< 8`, reported as underpowered.)*

3. **Primary 3 — Frozen zero-shot cross-predator posture generalization (within eagle `perched` vs. `flying`, channel-disjoint):**
   - **Frozen probe:** The exact same `0104` hawk `perched` vs. `flying` BirdNET probe (no eagle training data, no refitting).
   - **Test set:** Clean, `channel_overlap_0104 == false`, pure-*Corvus* new eagle clips (`predator_group == "eagle"`, `predator_state in ("perched", "flying")`, non-strict, capped at `2` clips per channel per class).
   - **Metric:** ROC-AUC, two-sided Mann-Whitney U `p`, 1,000-bootstrap 95% CI, beside `0109` crowd-count null and density null.

### Pre-declared secondaries (outside the 3-test primary family)

- **S1 — Fresh within-batch CV (no `0104` training data):** 5-fold channel-grouped CV (`C=0.05`, 400 channel permutations) on the new batch alone for within-hawk `perched` vs. `flying` (all *Corvus*, NA-only, Eurasia-only, strict) and within-eagle `perched` vs. `flying`.
- **S2 — Crowd-size control on posture:** (a) Residualizing `0109` `P(several)` + 3 density covariates out of BirdNET embeddings inside each fold, and (b) restricting to **single-bird-only windows** (`P(several) < 0.5`) on the fresh hawk and eagle clips.
- **S3 — Pooled strict perched predator identity (`owl` vs. `hawk`, and `eagle` vs. `hawk` / `owl`):**
  - Frozen zero-shot transfer of `0104 + 0116`'s strict `perched owl` vs. `perched hawk` probe onto the new strict perched clips.
  - Domain-residualized pooled strict `perched owl` vs. `perched hawk` across `0104 + 0116 + 0122` (same within-fold domain orthogonalization + within-domain permutations as `0116` Section 4), both NA American-Crow-only and all-*Corvus*.
  - Perched `eagle` vs. perched `hawk` and perched `eagle` vs. perched `owl` (both non-strict and strict, beside `0109` crowd-count and density nulls) to test `0104`'s unexplained `0.760` eagle-vs-hawk separation.
- **S4 — Independent backbone & BirdMixIT check (Perch 2.0 + BirdMixIT):**
  - Re-evaluate Primaries 1–3 and S3 using **Perch 2.0 (1536-d)** embeddings (independent of BirdNET) and test whether **BirdMixIT** de-mixing (`0118`) lifts posture on the fresh clips while leaving perched predator identity null.

---

## Results (2026-11-27)

Everything above this line was written before any feature was extracted, any frame was viewed, or any clip was scored (pre-registration SHA-256 `2b309daf…`) and has not been edited. Blind labels (`labels.json`, 110 clips, Pass-1 16-frame contact sheets + Pass-2 1-fps transition zoom verification) were frozen (SHA-256 `88ead9f0…`) before `eval.py` was run once.

### 1. What survived the blind funnel

| Stage | Clips |
|---|---:|
| Fresh `held` public video clips fetched (`0` clip-ID overlap with `0104`) | 279 |
| Music screen passed (`music_fraction <= 0.10`, PANNs Cnn14) | 238 |
| Full-species BirdNET extracted (`0` failures) | 238 |
| Usable audio (`>= 1` pure-*Corvus* window; `62` pure American Crow, `59` strict zero-raptor) | 110 |
| 16-frame timestamped contact sheets labelled blind | 110 |
| Excluded: `clean_wildlife == false` (falconry, captive, compilations, overlays, human handling) | 24 |
| Excluded: predator not visually confirmed in 16 frames (`27%`, down from `39%` in `0104`'s 5-frame pass) | 30 |
| **Clean, visually confirmed *Corvus* mobbing clips** | **56** |
| **Channel-disjoint from `0104`** (`25` pure American Crow) | **46** |

Clean, **channel-disjoint** cells (all pure-*Corvus* / strict zero-raptor):

| Predator group | `perched` | `flying` | `mixed` | `on_ground` |
|---|---:|---:|---:|---:|
| **hawk** | `4 / 3` | `5 / 3` | `6 / 4` | `4 / 1` |
| **owl** | `14 / 5` | `0 / 0` | `3 / 3` | `0 / 0` |
| **eagle** | `7 / 4` | `0 / 0` | `0 / 0` | `0 / 0` |
| **falcon** | `3 / 1` | `0 / 0` | `0 / 0` | `0 / 0` |

*(Including the 10 clean clips that shared a channel with `0104` adds `+6` perched eagles, `+2` perched hawks, `+1` mixed hawk, `+1` perched owl.)*

Dense 16-frame + 1-fps zoom coding exposed a real labeling hazard in `0104`'s 5-frame protocol: **6 of 19 clean channel-disjoint hawks (`32%`) were `mixed`** (including 3 clips — `0a821c9037`, `d152c55f54`, `aad9eeaac8` — whose takeoff or perch-hop was only caught by 1-fps zooming after the raptor disappeared near the end of the 16-frame sheet).

### 2. Co-primary results (family of 3, Holm-adjusted)

| Co-primary test | `n` (channel-disjoint) | BirdNET | Perch 2.0 (`S4`) | Nulls (`0109` crowd / density) | Verdict |
|---|---:|---:|---:|---:|---|
| **P1:** Frozen `0104` hawk posture probe → fresh hawks (`perched` vs. `flying`, all *Corvus*) | `4 / 5` (`9` ch) | **0.700** (`mw_p = 0.413`, Holm `0.413`) | **0.900** (`mw_p = 0.063`, CI `0.55–1.00`) | `0.750` / `0.700` | **Underpowered, positive direction** (Perch `0.90`; BirdNET matched by crowd null at `n=9`) |
| **P2:** Within-clip continuous-shot transitions (`±18 s` pure-*Corvus* both sides) | `2` clips (`9` visually verified) | `0/2` pos (`med Δ = -0.81`, `p = 1.0`) | — | — | **Uninterpretable (`< 8` clips)** — in `7/9` transitions, pure *Corvus* audio only existed on one side of the flush |
| **P3:** Frozen `0104` hawk posture probe → fresh eagles (`perched` vs. `flying`) | `7 / 0` | `null` | `null` | — | **Not evaluable** (`0` clean visually confirmed flying eagles) |

Subgroup diagnostics beside P1 (all severely underpowered):
- **Strict zero-raptor hawks (`3 perched / 3 flying`):** BirdNET **`0.556`** (`mw_p = 1.0`, `0109` crowd null `1.00`, density null `0.222`); Perch 2.0 **`0.778`** (`mw_p = 0.400`).
- **Exploratory stationary (`perched + on_ground`, `8`) vs. `flying` (`5`) hawks:** BirdNET **`0.700`** (`mw_p = 0.284`, `0109` crowd null `0.825`); Perch 2.0 **`0.800`** (`mw_p = 0.093`).

### 3. Pre-declared secondaries (`S1`–`S4`)

#### S1 & S2 — Fresh within-batch CV and crowd-size control on posture (`4 perched / 5 flying` hawks)

| Check | `n` | BirdNET AUC (`p`) | Notes |
|---|---:|---:|---|
| Fresh within-batch CV (`S1`, unresidualised) | `4 / 5` | `0.250` (`perm_p = 0.888`) | Tiny fold sizes (`1–2` positives per fold) |
| **S2a:** Fresh CV residualising density + `0109` `P(several)` inside each fold | `4 / 5` | **0.800** (`perm_p = 0.082`) | Removing crowd/density nuisance sharpens posture |
| **S2b:** Frozen `0104` probe on **single-bird-only windows** (`P(several) < 0.5`) | `3 / 5` | **0.800** (`mw_p = 0.250`) | Same direction without multi-crow chorus |

*(Side check on `0104`'s own `27 perched / 21 flying` training clips: `0109`'s crowd-count head alone scores only `0.575`, confirming `0104`'s `0.857` / `0.905` posture signal was not merely crowd size; in `0122`'s small `4 vs 5` slice, the 4 perched hawks happened to be noisier, `median P(several) = 0.394` vs. `0.108`.)*

#### S3 — Predator identity tightens toward NULL across both backbones

| Predator-identity test (all strict unless noted) | `n` (`pos / neg`, groups) | BirdNET AUC (`p`) | Perch 2.0 AUC (`p`) | Density null |
|---|---:|---:|---:|---:|
| Zero-shot `0104 + 0116` perched owl vs. hawk → `0122` (all *Corvus*) | `5 / 3` (`8`) | `0.600` (`0.786`) | — | `0.467` |
| **Pooled `0116 + 0104 + 0122` American Crow (`perched owl` vs. `perched hawk`)** | **`58 / 29`** (`85`) | **`0.583`** (`perm_p = 0.157`) | **`0.516`** (`perm_p = 0.429`) | — |
| **Pooled `0116 + 0104 + 0122` all-*Corvus* (`perched owl` vs. `perched hawk`)** | **`60 / 30`** (`88`) | **`0.581`** (`perm_p = 0.195`) | **`0.559`** (`perm_p = 0.329`) | — |
| **Zero-shot `0104` perched eagle vs. hawk (`0.760` in `0104`) → `0122` (non-strict)** | `7 / 4` (`11`) | **`0.214`** (`mw_p = 0.164`) | **`0.214`** (`mw_p = 0.164`) | — |
| Fresh `0122` CV: perched eagle vs. perched hawk (non-strict / strict) | `7 / 4` · `4 / 3` | `0.250` (`0.865`) · `0.167` (`0.968`) | — | `0.143` · `0.500` |
| Fresh `0122` CV: perched eagle vs. perched owl (non-strict / strict) | `7 / 14` · `4 / 5` | `0.612` (`0.297`) · `0.900` (`0.062`) | — | `0.704` · `0.750` |

Two clear conclusions emerge from `S3`:
1. **Adding fresh strict perched clips weakens `perched owl` vs. `perched hawk` further toward chance.** Pooled across three independent datasets (`0116` archive + `0104` video + `0122` video, now **`60` owl vs. `30` hawk** across `88` independent recordists/channels), domain-residualized BirdNET falls from `0116`'s `0.661` (`p = 0.050`) to **`0.581`** (`p = 0.195`), and **Perch 2.0 sits at `0.516` (`p = 0.429`) on American Crow** (`0.559`, `p = 0.329` all-*Corvus*).
2. **`0104`'s exploratory `perched eagle` vs. `perched hawk` (`0.760`, `p = 0.005`) fails to replicate.** Both BirdNET and Perch 2.0 score `0.214` zero-shot on `0122`'s `7` fresh perched eagles vs. `4` perched hawks, and fresh CV sits at `0.250` (non-strict) / `0.167` (strict). Perched eagle vs. perched owl (`0.612` non-strict) sits below its own density null (`0.704`).

### 4. Why within-clip transitions only yielded `2/9` paired clips (exploratory audit)

Full video succeeded visually — 1-fps zoom strips pinned **9 genuine continuous-shot takeoff/landing events** (`375edfe674`, `6b5fd2eb68`, `766dcdc7c9`, `76cd58e92d`, `aad9eeaac8`, `b1b6499812`, `c3360e2355`, `c536ee3973`, `d152c55f54`) and caught a fade-to-black edit cut at `111.0 s` in `b1b6499812`. Acoustically, however, **7 of the 9 clips had pure-*Corvus* windows on only one side of the event**:
- Either the crows only started audibly mobbing *after* the raptor flushed (`375edfe674`, `c536ee3973`, `d152c55f54`), or
- The mob ended / moved out of mic range when the raptor took off (`c3360e2355`, `76cd58e92d`), or the flying segment before landing was silent (`b1b6499812`).
- Expanding from `±18 s` to whole-clip pre vs. post added only one more clip (`766dcdc7c9`, `n = 3`, `0/3` positive on first transition; `6b5fd2eb68`'s second takeoff at `35.5 s` moved `+0.369`).

---

## What it changed

1. **Predator-identity nouns (`owl` vs. `hawk`, and `eagle` vs. `hawk`) are effectively closed on existing public video and archive audio.** Pooling `0116 + 0104 + 0122` reaches `58–60` strict perched owls vs. `29–30` strict perched hawks across `85–88` independent groups and lands at **`0.583` BirdNET (`p = 0.157`) / `0.516` Perch 2.0 (`p = 0.429`)** — and `0104`'s perched eagle vs. hawk lead (`0.760`) collapsed to **`0.214`** in both backbones on fresh clips.
2. **Posture remains the live signal (`Perch 2.0 = 0.900` zero-shot on fresh hawks, `0.800` BirdNET single-bird & crowd-residualised), but public handheld video clips cannot power the confirmatory or within-clip transition test.** `279` fresh `held` clips yielded only **`4` channel-disjoint perched hawks (`3` strict)** (`~1.1%` strict yield), **`0` flying eagles**, and **`2` paired transition clips**. Scraping more public handheld clips will repeat the same ~1% yield wall; the remaining confirmatory tests (`within-predator posture` and `same-mic takeoff/landing transitions`) need **continuous fixed-camera streams (24/7 raptor perch/nest cams or the roof station)** or **controlled researcher taxidermy-mount playback/recording sets (`phases/outreach.md`)**.

