# 0126 — Can crow motion in video pair a summon (recruitment) call?

> **Pre-registration (written and frozen 2026-12-06 before scanning any video audio, extracting any visual motion tracks, viewing any frames, or scoring any probe).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything reported outside that protocol is labelled **exploratory**.

## Question

Experiment `0119` tested single-bird recruitment (`Solo -> Crowd`) in audio-only archive recordings (`5,161` American Crow files) and found a null (`0.549` residualized BirdNET, Holm `p = 0.219`). Audio alone has a fundamental blind spot: it can only detect "arrival" when a noisy multi-bird chorus begins vocalizing (`P_several >= 0.924`), missing every quiet visual arrival where one crow calls and one or more crows silently fly in to join it (e.g., for food, social gathering, or perching).

This experiment uses the local corpus of **clean short crow video clips with synchronized audio** (`music_fraction <= 0.10`, `duration >= 12.0 s`) to pair **crow vocalizations** with **automated visual bird detection & crow motion tracking** — and then **blindly verify** candidate call-to-arrival events from timestamped video contact sheets — to ask:

1. **Behavioral pairing (lag asymmetry):** Across all camera-stable *Corvus* clips, does visual crow arrival (`Δn_birds`, new birds entering frame, or crow-localized motion) increase significantly *after* a low-crowd crow call (`[+1, +10 s]`) relative to *before* (`[-8, -1 s]`) and a within-clip time-shuffled null?
2. **Acoustic signature (verified summon vs. matched no-arrival):** When a solo/low-crowd crow calls and other crow(s) visibly arrive afterward in a continuous stable shot, does that focal call differ acoustically from a matched solo/low-crowd call followed by no arrival — after controlling for uploader/backyard, crowd density, SNR, species, human feeding, and crow-free background acoustics?
3. **Form & cadence (timbre-free):** Does a summon call differ in MFCC-free single-caw prosody (`prosody_15d`: pitch, duration, harshness, bandwidth) or bout syntax (`bout_syntax_28d`: caw count, rate, inter-caw interval, acceleration)?

---

## Pre-declared protocol

### 1. Corpus funnel & opaque grouping (blind to acoustics & video)

- **Eligible clips:** All short video clips in the local video corpus having both video and audio tracks, automated PANNs `music_fraction <= 0.10` (or clean audio if unlabelled), and verified video duration `>= 12.0 s`.
- **Opaque keys:** Every clip receives a 10-char SHA-256 `key`, and every uploader/author receives a 10-char SHA-256 `uploader` key. All cross-validation splits, bootstraps, and permutation tests group strictly by `uploader`.
- **Audio cap:** Up to the first `120.0 s` of each clip (`audio_scan.py`).
- **Usable-call gate (applied before vision tracking):** A clip enters visual tracking iff full-species BirdNET (`min_conf = 0.05`, 3 s grid) detects `>= 1` **usable *Corvus* window** (`any Corvus >= 0.25`, no raptor `>= 0.10` in the clip unless flagged `has_raptor` for stratification) whose end leaves **`>= 6.0 s`** of remaining video (`duration_s - end_s >= 6.0`).

### 2. Acoustic features cached per clip (before visual coding)

For every clip surviving Stage 1, cache:
- Full-species BirdNET detections (`min_conf = 0.05`, 3 s windows) and `1024-d` embeddings for every *Corvus* window (`any Corvus >= 0.25`) AND every **crow-free background window** (`max Corvus < 0.05` and `max raptor < 0.05`, up to `10` per clip).
- `0109`'s frozen BirdNET crowd-count probability `P(several)` per *Corvus* window, `0105`'s `CallingIntensity` caw rate & duty cycle, per-window `snr_db` & `crow_rms_db` (`700–4500 Hz`), and `0103`'s `caw_44d` single-caw waveform features (including exact caw onset/offset timestamps and MFCC-free `prosody_15d`).
- **Phase-leak control (`0119`):** Isolated focal caw centered inside a 3.0 s zero buffer embedded with BirdNET (`1024-d`), removing 3 s grid alignment leakage.
- **Bout syntax (`0115` `bout_syntax_28d`):** Computed over segmented caws in `[t_call - 1.5 s, t_call + 4.5 s]` around each focal *Corvus* window.
- **5-class analyzer probabilities:** Existing American Crow call-type head (`alarm`, `begging`, `contact`, `mob`, `rattle`) scored on every *Corvus* window.

### 3. Automated crow motion & arrival tracking (`vision_scan.py`)

For every clip surviving Stage 1, decode video at **1.0 fps** (up to `90 s`, longest side scaled to `640 px`) and run cached COCO `FasterRCNN_MobileNet_V3_Large_FPN` (`min_size=640, max_size=800, box_score_thresh=0.25`) per frame:
- **`n_birds(t)`:** Count of `bird` detections at score `>= 0.40` (and high-confidence `>= 0.55`).
- **`bird_area(t)`:** Total normalized bounding-box area of `bird` detections (`>= 0.40`).
- **`new_birds(t)`:** Count of `bird` detections at frame `t` (`>= 0.40`) whose max IoU with any `bird` box (`>= 0.30`) at frame `t-1` is `< 0.15` (captures a bird flying into frame or leaping/swooping into a new region).
- **`crow_motion(t)`:** Mean normalized center displacement of IoU-matched bird boxes plus bird-box interior pixel diff minus background median pixel diff (isolates crow wing-flap / hop / flight motion from camera shake).
- **`n_persons(t)`:** Count of `person` detections (`>= 0.45`), for human-feeder / food-throw auditing.
- **`bg_diff(t)` and `is_cut(t)`:** Median absolute pixel difference outside bird boxes (`0..1` scale); frames with `bg_diff > 0.14` are flagged as severe camera pans or jump-cuts (`is_cut = true`).

### 4. Automated event selection & blind visual verification

- **Focal call selection (per clip, blind to embeddings):** Pick the earliest low-crowd *Corvus* window (`any Corvus >= 0.25`, `P(several) < 0.70`, `end_s <= min(duration_s, 90.0) - 6.0`, `start_s >= 0.0`). Record its exact first/main caw timestamp `t_call` (from `0103` caw segmentation, fallback `start_s + 1.5`).
- **Automated motion metrics around `t_call`:**
  - `pre` span: `[max(0, t_call - 6), t_call]`
  - `post` span: `[t_call + 1, min(dur, t_call + 12)]`
  - `delta_n_birds = max(n_birds in post) - median(n_birds in pre)`
  - `delta_mean_birds = mean(n_birds in post) - mean(n_birds in pre)`
  - `post_new_birds = sum(new_birds in post)`
  - `stable_post = (max(bg_diff in [t_call, t_call+10]) <= 0.14)`
- **Blind visual coding pool (`make_sheets.py`):** Select up to `80` top candidate arrival clips (`delta_n_birds >= +1` and camera-stable) and up to `80` matched non-arrival control clips (same duration/species bracket, `delta_n_birds <= 0`, `post_new_birds <= 1`, camera-stable), plus up to `30` candidate departure clips (`n_birds` drops from `>= 1` to `0`) for `S2`. Render **16-frame timestamped contact sheets** spanning `[max(0, t_call - 4), min(dur, t_call + 14)]` with a marker showing `t_call` ONLY (completely blind to audio features, BirdNET/Perch scores, call type, and post title/caption!).
- **Blind visual schema (`labels.json`):** For every coded clip, record:
  - `clean_clip`: `bool` (`false` for compilations, jump cuts, non-corvid birds, captive/pet indoor clips without free arrivals, or unintelligible blur)
  - `camera_pan_artifact`: `bool` (`true` if apparent bird count change is caused by camera panning/zooming rather than a bird physically moving/arriving)
  - `corvus_visible_at_call`: `0` / `1` / `2+` (number of crows visible near `t_call`)
  - `post_event`: `"arrival"` (new crow(s) physically fly/walk into scene after `t_call`), `"approach"` (visible crow(s) move notably closer without new bird entering), `"departure"` (visible crow(s) fly/walk away after `t_call`), `"stationary"` (no arrival, approach, or departure during the post window), `"ambiguous"`
  - `arrival_t_s`: `float | null` (earliest visually verified arrival timestamp if `post_event == "arrival"`)
  - `human_trigger`: `bool` (visible person/hand throwing food, gesturing, or clearly triggering the motion)
  - `raptor_visible`: `bool`
- **Freeze:** `labels.json` is written and SHA-256 hashed **before** Perch 2.0 GPU extraction and single-shot `eval.py`.

### 5. Co-primary tests (Holm–Bonferroni corrected family of 3, `alpha = 0.05`)

1. **Primary 1 — Time-Locked Call -> Visual Arrival Lag Asymmetry (Automated Vision, ALL camera-stable low-crowd *Corvus* clips):**
   - **Test set:** All clips with a low-crowd focal call (`P(several) < 0.70`, `t_call >= 4.0 s`, `dur - t_call >= 10.0 s`, zero jump cuts in `[t_call - 4, t_call + 10]`, at most `1` clip per uploader by sorted key so uploaders are independent).
   - **Measure:** Paired within-clip shift `D_i = mean(n_birds in [t_call + 1, t_call + 10]) - mean(n_birds in [t_call - 4, t_call - 1])` (and companion `new_bird_rate` shift).
   - **Test:** Two-sided Wilcoxon signed-rank test against `0` AND against within-clip random-timestamp null (`1,000` permutations of `t_call` inside valid `[4, dur - 10]` spans). Pass bar: positive shift (`post > pre`) with Holm `p < 0.05` exceeding the random-timestamp null.

2. **Primary 2 — Acoustic Separability of Blindly Verified `arrival` vs. `stationary` Calls (Perch 2.0 `1536-d`, Uploader-Grouped CV, Crowd & SNR Residualised):**
   - **Test set:** All `clean_clip == true`, `camera_pan_artifact == false`, `raptor_visible == false` clips with `post_event == "arrival"` (`y = 1`) vs. `post_event == "stationary"` (`y = 0`), capped at `3` clips per uploader per class.
   - **Model & metric:** 5-fold `StratifiedGroupKFold` grouped by `uploader` (`StandardScaler + LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")`, 400 uploader-level permutations, seed `42`) on Perch 2.0 (`1536-d`, 5 s window centered on `t_call`), with `[P(several), snr_db, crow_rms_db]` regressed out inside each fold. Pass bar: `AUC >= 0.65` and Holm `p < 0.05` (with `n >= 15` per class; reported as underpowered if `< 15`).
   - **Mandatory confound audits (`0119` / `0125`):** Crow-free background-only AUC, background-subtracted (`emb_focal - emb_bg`) AUC, nuisance-only AUC, species-only & American-Crow-only subgroup AUC, and `human_trigger == false` subgroup AUC.

3. **Primary 3 — Timbre-Free Prosody & Bout Syntax (`prosody_15d` & `bout_syntax_28d`) on Blindly Verified `arrival` vs. `stationary`:**
   - **Test set & CV:** Exact same verified clips and 5-fold uploader-grouped splits as Primary 2.
   - **Model & metric:** Concatenated MFCC-free `prosody_15d + bout_syntax_28d` (`43-d`, zero MFCCs/channel timbre), crowd & SNR residualised in-fold, `C = 0.05`, 400 uploader permutations. Pass bar: `AUC >= 0.65` and Holm `p < 0.05`. Individual feature SMDs (`caw_rate`, `caw_dur`, `f0_med`, `caw_count`, `ici_med`, `wiener_entropy`) reported descriptively.

### 6. Pre-declared secondaries

- **S1 — Alternative audio backbones & phase-leak control:** Isolated caw-centered BirdNET `1024-d`, 3 s window BirdNET `1024-d`, full `caw_44d`, and existing 5-class analyzer call-type probabilities (`alarm`, `begging`, `contact`, `mob`, `rattle`).
- **S2 — Motion taxonomy (`arrival` vs. `approach` vs. `departure` vs. `stationary`):** Check whether *departure/takeoff* or *approach* pairs more strongly with acoustics than *arrival*.
- **S3 — Full-corpus automated pairing (no manual subsetting):** Across ALL camera-stable low-crowd *Corvus* clips (`~500–900` clips), test whether automated `delta_n_birds >= +1` vs. `<= 0` and continuous `crow_motion_post` are predictable from BirdNET / `prosody_15d` / `bout_syntax_28d` under uploader-grouped CV (with crow-free background audit).
- **S4 — Verified summon showcase:** Export exact timestamps, species, acoustic stats, and opaque keys for the cleanest visually verified `arrival` clips so Ben can inspect and listen to them directly.

---

## Results (2026-12-06)

**Answer: no — all three co-primary tests are null (Holm `p = 0.651–0.920`), and the pre-registered forensic audits caught why handheld public videos cannot cleanly pair a summon call.**

Everything above this line was written and frozen before any audio scan, vision tracking, frame viewing, or evaluation (pre-registration SHA-256 `e592eead47f3…`) and has not been edited. Blind visual labels (`labels.json`, `145` shuffled 16-frame contact sheets coded strictly from frames by 5 blind coders, deduplicated by exact audio hash + center-crop perceptual correlation) were frozen (SHA-256 `cd7fda2dd065…`) before GPU Perch 2.0 extraction (`4,548` vectors across `775` clips) and single-shot `eval.py` execution (`results.json`).

### 1. Corpus funnel & blind visual verification yield

| Stage | Clips | Notes |
|---|---:|---|
| Clean short video clips discovered (`music_fraction <= 0.10`, `>= 12 s` hint) | 4,071 | `video.mp4` + `audio.mp4` |
| Usable *Corvus* calls (`any Corvus >= 0.25`, `>= 6 s` video tail after call) | **1,480** | `898` uploaders (`731` American Crow, `159` Hooded, `138` Fish, `102` Jackdaw, `97` Raven, `70` Carrion, `55` Rook, `49` House) |
| Faster R-CNN 1 fps vision tracking succeeded | **1,447** | `988` camera-stable (`max_bg_diff_post <= 0.14`) |
| Eligible low-crowd (`P_several < 0.70`), non-raptor, camera-stable clips | **775** | `484` automated `delta_n_birds >= 1`, `418` automated stationary |
| Shuffled blind 16-frame contact sheets coded (`60` arr / `60` stat / `25` dep) | **145** | Strictly frame-only, blind to audio, titles, and auto-buckets |
| Excluded: camera-pan / zoom artifacts (`camera_pan_artifact == true`) | 30 | `20.7%` of automated candidates even after `bg_diff <= 0.14` |
| Excluded: non-clean (`5` duplicate cross-posts, `1` still image, `1` captive aviary, `1` jump-cut) + `1` visible hawk | 9 | — |
| **Clean, non-pan, non-raptor verified clips** | **106** | **`22` `arrival`, `71` `stationary`, `7` `departure`, `4` `approach`, `2` `ambiguous`** |

**Critical yield finding (blind `corvus_visible_at_call` × `post_event`):**
- Among the **`22`** verified clean `arrival` clips: **`19`** already had **`2+` crows** actively foraging on a street/parking lot/park before the call (background flock turnover), **`2`** had `0` crows visible at the call, **`4`** were triggered directly by a visible human throwing food, and **only `1` single clip (`B030` / `c43af00b90`)** showed **1 solo perched crow calling (`9.35 s`) followed by a 2nd crow flying in (`10.5–14.6 s`)** with no visible human.
- By contrast, **`51 / 71`** (`71.8%`) of verified `stationary` clips were **1 close-up solo crow** perched on a railing, bench, wire, or branch (`20 / 71` had `2+` crows).

### 2. Co-primary results (Holm–Bonferroni corrected family of 3)

| Co-primary test | Achieved `n` (uploaders) | Primary Result | Raw `p` | Holm `p` | Pre-reg Verdict |
|---|---:|---|---:|---:|---|
| **P1: Time-locked Call → Visual Arrival Lag Asymmetry** (all camera-stable low-crowd *Corvus* clips) | `231` uploaders (`506` broader `t >= 0`) | `mean Δn_birds = +0.0167` (`med 0.0`), **below** random-timestamp null (`+0.0931`); `Δnew_birds_rate = +0.005` vs. null `+0.0669` | `0.9201` | **`0.9201`** | **NULL** |
| **P2: Perch 2.0 (`1536-d`) on Verified `arrival` vs. `stationary`** (uploader-grouped CV, crowd + SNR resid.) | `22` pos / `70` neg (`19` / `62` uploaders) | **AUC `0.5714`** (`95% CI: 0.437–0.699`; raw `0.5792`; nuisance-only `0.5227`) | `0.2170` | **`0.6510`** | **NULL** |
| **P3: Timbre-Free Prosody + Bout Syntax (`prosody_15d + bout_28d`)** on verified `arrival` vs. `stationary` | `22` pos / `70` neg (`19` / `62` uploaders) | **AUC `0.5448`** (`95% CI: 0.381–0.712`; `prosody_15d` `0.5351`, `bout_28d` `0.5604`) | `0.2993` | **`0.6510`** | **NULL** |

### 3. Forensic confound audits (mandatory `0119` & `0125` checks + exploratory post-hoc audit)

1. **Filming survivorship bias in P1:** In handheld crow videos, a *random* cut-free timestamp averages **`+0.0931` more birds** in `[t+1, t+10]` than `[t-4, t-1]` (`broader t >= 0`: `+0.0547`, Wilcoxon `p = 0.038`) because recordists press record when a first crow arrives and keep rolling as others join or as they reframe. Time-locking to the focal *Corvus* call produces *less* post-call increase (`+0.0167`) than the within-clip random-timestamp null (`+0.0931`, `p = 0.920`), and the `new_birds` lag curve is completely flat across `τ = -4..+10 s` (`-1 s: 0.524`, `0 s: 0.437`, `+1..+10 s: 0.264–0.515`).
2. **Why naive 3 s BirdNET (`S1`) scored `0.7188` (`p = 0.0125`) — and why it is a confound, not a summon call:**

   | Representation / Confound Audit (`arrival` vs. `stationary`) | `n` (pos / neg) | AUC (95% CI) | Perm `p` |
   |---|---:|---:|---:|
   | **Perch 2.0 focal 5 s** (crowd + SNR resid., P2) | `22 / 70` | `0.5714` (`0.437–0.699`) | `0.217` |
   | **Perch 2.0 focal probe scored on crow-free BG windows (`0125` audit)** | `19 / 59` | **`0.6601`** (`0.512–0.797`) | **`0.047`** |
   | **Perch 2.0 BG-only CV** (trained & tested strictly on crow-free BG) | `19 / 59` | **`0.6619`** (`0.519–0.798`) | `0.085` |
   | **Perch 2.0 BG-subtracted (`focal - bg`)** | `19 / 59` | `0.5807` (`0.438–0.720`) | `0.244` |
   | Perch 2.0 species-resid. / American Crow only / `human_trigger == false` | `22/70` · `13/24` · `18/68` | `0.599` · `0.593` · `0.653` | `0.145` · `0.254` · `0.072` |
   | **BirdNET 3 s window** (crowd + SNR resid., S1) | `22 / 70` | `0.7188` (`0.578–0.841`) | `0.0125` |
   | **BirdNET 3 s probe scored on crow-free BG windows (`0125` audit)** | `19 / 59` | **`0.6369`** (`0.486–0.779`) | `0.062` |
   | **Exploratory: BirdNET 3 s BG-subtracted (`focal - bg`)** | `19 / 59` | **`0.4272`** | `0.741` |
   | **BirdNET isolated focal caw centered in 3 s zero buffer (`0119` audit)** | `18 / 61` | **`0.4964`** (`0.334–0.634`) | `0.529` |
   | **Exploratory: Matched `2+` flocks ONLY** — Perch resid. / BirdNET BG-sub | `19 / 20` | **`0.5211`** / **`0.4202`** | `0.483` / `0.716` |
   | Full `caw_44d` (crowd + SNR resid., S1) | `22 / 70` | `0.5494` (`0.405–0.697`) | `0.299` |

   Both pre-registered audits independently expose the BirdNET 3 s score:
   - **Scene/background acoustics leak (`0125`):** Because `19/22` arrival clips are wide outdoor park/parking-lot/street flock scenes while `51/71` stationary clips are close-up solo birds on balconies/railings/branches, crow-free background audio alone separates them at **`0.660–0.662` Perch / `0.637` BirdNET**. Subtracting each clip's own crow-free background collapses BirdNET 3 s from `0.69–0.72` to **`0.427`** (`0.420` inside matched `2+` flocks), and Perch inside matched `2+` flocks drops to **`0.521`**.
   - **Isolated-caw control (`0119`):** Centering the segmented focal caw inside a 3 s zero buffer collapses BirdNET to exact chance (**`0.4964`**, `p = 0.529`), matching `caw_44d` (`0.549`) and `prosody_15d` (`0.535`).
   - **Existing 5-class call-type head (`S1`):** None of the 5 call types shifted significantly (`alarm call` mean `0.488` vs `0.262`, MWU `p = 0.233`; `begging` `0.230` vs `0.329`, `p = 0.353`; `rattle` `0.113` vs `0.083`, `p = 0.540`; `song` `0.309` vs `0.321`, `p = 0.978`; `flight call` `0.002` vs `0.006`, `p = 0.574`). Median `caw_rate` (`1.0` vs `1.0`), `duty_u` (`0.222` vs `0.248`), and `snr_db` (`17.5` vs `18.3 dB`) were also indistinguishable.

### 4. Secondaries `S2`–`S4`

- **`S2` (Motion taxonomy):** `departure` vs. `stationary` (`7 vs 70`: Perch `0.490` `p = 0.550`; `form43` `0.731` wide CI `[0.459, 0.946]` `p = 0.093`), `arrival` vs. `departure` (`22 vs 7`: Perch `0.662` `p = 0.166`; `form43` `0.578`), `any_motion` vs. `stationary` (`33 vs 70`: Perch `0.542` `p = 0.329`; `form43` `0.459` `p = 0.665`). `approach` (`n = 4`) was underpowered.
- **`S3` (Full-corpus automated pairing, `n = 337 vs 296`, `261 vs 251` uploaders):** Automated `delta_n_birds >= 1` vs. `<= 0` reached only weak, sub-bar separation (`Perch` `0.5723` `p = 0.020`, `BirdNET` `0.5460` `p = 0.076`, `form43` `0.5845` `p = 0.0066`; Perch BG-only `0.5461`, `Z-only` with `pre_mean_birds + duration + species` already `0.6058`, leaving `Perch` `0.552` and `form43` `0.582` residualised). Given `20.7%` camera-pan contamination and higher baseline flock size (`pre_mean_birds` mean `1.28` vs. `0.54`), automated handheld bird-count deltas do not isolate a clean summon signal.
- **`S4` (Cleanest verified non-human arrival examples):** The sole clean solo-crow → arrival clip in the 145-sheet blind audit is `c43af00b90` (`B030`, American Crow, focal call at `9.35 s`, `alarm call`, `caw_dur = 0.216 s`, `F0 = 975 Hz`, 2nd crow appears on parapet at `10.5 s` and drops onto rooftop at `14.6 s`). The other top non-human verified arrivals (e.g. `41ff217c5f` suburban street 2→3 crows, `e7876bf66b` flat roof 2→3 crows, `c690318b31` flock landing on roofline, `46cd161fb1` empty yard → flock flying in) span mixed call types (`alarm call`, `rattle`, `begging`, `song`) with no shared acoustic cluster.

## Limits

- Handheld short public videos are recorded *after* something interesting starts (producing the `+0.093` random-timestamp upward bird-count drift and near-zero yield of true solo-scout discovery calls before a crowd gathers) and vary wildly in microphone distance and scene ambience (producing the `0.660` crow-free background leak).
- This rules out mining a summon call from opportunistic handheld short videos, **not** the biological existence of food-recruitment calling in corvids (e.g. raven "yells" or crow assembly bouts). Testing whether a solo crow's first food-discovery call recruits silent arrivals requires a **stationary fixed camera + continuous single-mic feeder station** (`phases/roof-station.md`), where camera pans are impossible, the microphone/background is identical between `1 -> 2+` arrivals and `1 -> 1` non-arrivals, and the first solo crow's arrival is always captured from `t = 0`.

## What it changed

1. **Closes the handheld-video motion-pairing route for summon calls:** Do not build an automated bird-motion-to-call summon miner over handheld short video clips. Even with Faster R-CNN object tracking and background-diff stability gating, `~21%` of automated arrival candidates are camera pans, filming survivorship bias swamps call-locked arrival asymmetry (`+0.017` vs. `+0.093` random-timestamp null), solo→arrival yield is `< 1%` (`1/145`), and background-scene acoustics (`0.660` BG-only) overpower the actual vocalization (`0.496` isolated caw, `0.427` BG-subtracted BirdNET, `0.521` Perch in matched flocks).
2. **Reinforces the fixed-station design in `phases/roof-station.md`:** Just as `0123`/`0125` proved handheld videos leak background acoustics on predator posture, `0126` proves handheld videos leak scene/flock acoustics and suffer filming-onset bias on recruitment. Any future summon/recruitment test belongs on a fixed backyard/rooftop camera + continuous mic where `1 -> 2+` arrivals vs. `1 -> 1` solo visits share the exact same background and capture the scout's first call from the start.
