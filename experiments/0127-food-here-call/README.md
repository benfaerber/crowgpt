# 0127 — Is there an adult "food here" / feeding call?

> **Pre-registration (written and frozen 2026-12-06 before selecting blind sheets, viewing any video frames, extracting new Perch embeddings, or running any classifier).**
> Everything under **Pre-declared protocol** is fixed in advance. Anything reported outside that protocol is labelled **exploratory**.

## Question

Earlier archive work gave a mixed, incomplete picture of crow food calling:
- `0110` scored archive-trained BirdNET `food_foraging` at `0.650` (`95% CI: 0.52–0.77`, `n = 22` sealed non-archive events), falling to **`0.619` (`0.49–0.74`)** once crowd size was removed — and tested `food_foraging` against a mixture dominated by `raptor_mobbing` and `begging`.
- `0113` saw single-bird `food_foraging` reach `0.697` in archive CV with slower caw rate (`-0.49 SD`), but never tested Perch 2.0, never isolated `food` from `raptor_mobbing`/`begging`, and never tested out-of-domain transfer to feeding videos.
- `0126` scanned `4,071` clean short crow videos and cached acoustic features (`1,480` usable *Corvus* clips across `898` uploaders), including `~188` adult non-raptor clips mentioning food/feeding/peanuts.

This experiment tests whether **adult crows** (strictly excluding juvenile begging and raptor mobbing) emit an acoustically distinct **"food here" / feeding** call across **two independent domains** — clean audio archives (`0102` + `0110`) and blindly visually verified short feeding vs. non-feeding videos — while enforcing `0119`'s isolated-caw phase audit and `0125`'s crow-free background-leak and camera-distance audits.

---

## Pre-declared protocol

### 1. Domain A — Clean audio archives (`0102` + `0110`, American Crow)

- **Source:** Cached Perch 2.0 (`1536-d`), CrowGPT Dual-AR `b4`, and BirdNET (`1024-d`) embeddings from `0112-representations/` over `0102`'s witnessed Xeno-canto + Macaulay recordings and `0110`'s sealed non-archive corpus.
- **Adult non-predator food contrast:** `food_foraging` (`y = 1`) vs. `roost_gathering + flight_contact` (`y = 0`, excluding `begging` and `raptor_mobbing` so the probe cannot shortcut on fledgling acoustics or mobbing alarms). Secondary `S3` also reports `food_foraging` vs. all non-begging adult contexts (`roost + flight + raptor_mobbing`).
- **Frozen archive Perch 2.0 food head:** Fit once on `0102 + 0110` pooled `food_foraging` vs. `roost_gathering + flight_contact` (`StandardScaler + LogisticRegression(C=0.05, solver="liblinear", class_weight="balanced")` with `P(several)` regressed out) for zero-shot transfer to Domain B.

### 2. Domain B — Blindly visually verified feeding vs. non-feeding adult videos (`make_sheets.py`)

- **Source pool:** The `1,480` usable *Corvus* short video clips from `0126` (`music_fraction <= 0.10`, `>= 12 s`), deduplicated by exact audio SHA-256 first, excluding `has_raptor == true` and excluding clips whose title/caption contains raptor or juvenile/begging terms (`baby`, `fledg`, `juvenile`, `chick`, `nestling`, `beg`, `begging`, `hawk`, `owl`, `eagle`, `falcon`, `mob`, `predator`, etc.).
- **Candidate sampling (blind to audio embeddings & call types):**
  - Up to `80` **candidate adult food clips** (title/caption contains food/feeding/peanut/treat/feeder/eat/snack terms; capped at `2` per uploader; preferring clips with crow-free background windows and American Crow balance).
  - Up to `80` **matched candidate non-food adult clips** (zero food/feeding/begging/raptor terms in title/caption; matched on American Crow proportion and duration; capped at `2` per uploader).
- **Blind visual verification:** Shuffle all `~160` candidates deterministically (`seed = 127`) into opaque IDs (`F001..F160`) and render 4×4 = 16-frame timestamped contact sheets spanning `[max(0, t_call - 4), min(dur, t_call + 14)]` with `[CALL]` marked ONLY — completely blind to title/caption, audio features, model scores, and candidate bucket.
- **Blind visual coding schema (`labels.json`):**
  - `clean_clip`: `bool` (`false` for indoor/captive pets, jump-cut compilations, still images, non-corvid species, or duplicate cross-posts)
  - `food_visible`: `"active_feeding"` (food, peanuts, bowl, feeder, bread, meat, carcass visible OR crow visibly eating/pecking/carrying food) | `"human_offering"` (person/hand clearly offering/tossing toward crow) | `"none"` (no food, bowl, feeder, or feeding visible)
  - `juvenile_begging`: `bool` (visually obvious juvenile wing-fluttering/gaping being fed by adult)
  - `raptor_visible`: `bool`
  - `scene_distance`: `"close"` (foreground/close-up crow, e.g. porch, balcony, bench, railing, lawn) | `"medium"` | `"far"` (distant tree, wire, roof, sky, wide street)
  - `corvus_count`: `"0"` | `"1"` | `"2+"`
  - `calling_before_eating`: `bool` (crow visibly calling/perched overlooking food/feeder or waiting for food, rather than pecking/chewing)
  - `notes`: concise visual description
- **Final Domain B labels (frozen before Perch extraction & `eval.py`):**
  - **`food_adult` (`y = 1`):** `clean_clip == true`, `not juvenile_begging`, `not raptor_visible`, AND `food_visible in ("active_feeding", "human_offering")` (visually verified food/feeding — text alone without visual confirmation is excluded from primary positive!).
  - **`nonfood_adult` (`y = 0`):** `clean_clip == true`, `not juvenile_begging`, `not raptor_visible`, `food_visible == "none"`, AND zero food terms in text (clean visually & textually confirmed non-food control!).
  - **Freeze:** `labels.json` is written and SHA-256 hashed before running GPU Perch 2.0 extraction for any uncached clips and single-shot `eval.py`.

### 3. Co-primary tests (Holm–Bonferroni corrected family of 3, `alpha = 0.05`)

1. **Primary 1 — Zero-Shot Archive → Video Transfer (`Perch 2.0 1536-d`, ZERO video training data):**
   - **Test:** Score the frozen Domain A (`0102 + 0110` archive `food_foraging` vs. `roost_gathering + flight_contact`, crowd-residualised) Perch 2.0 head **zero-shot** on all Domain B verified `food_adult` (`y = 1`) vs. `nonfood_adult` (`y = 0`) clips (capped at `2` per uploader per class).
   - **Metric:** ROC-AUC, two-sided Mann–Whitney U `p`, 1,000-bootstrap uploader-resampled 95% CI. Pass bar: `AUC >= 0.65` and Holm `p < 0.05`.
   - **Mandatory audits:** Same frozen archive probe scored on **crow-free background windows** of the exact same video clips, **background-subtracted** (`focal - bg`) zero-shot AUC, **American Crow only** subgroup, and **distance-matched (`close` only)** subgroup.

2. **Primary 2 — Within-Video Verified `food_adult` vs. `nonfood_adult` (`Perch 2.0 1536-d`, Uploader-Grouped CV, Crowd + SNR + Begging Residualised):**
   - **Model & metric:** 5-fold `StratifiedGroupKFold` grouped by `uploader` (`C = 0.05`, 400 uploader permutations, seed `42`), with `[P(several), snr_db, crow_rms_db, p_begging]` regressed out inside each fold. Pass bar: `AUC >= 0.65` and Holm `p < 0.05`.
   - **Mandatory confound audits (`0119` / `0125`):**
     - Crow-free background-only AUC (focal probe on BG + BG-only CV)
     - **Background-subtracted** (`emb_focal - emb_bg`) AUC
     - **Distance-matched (`scene_distance == "close"` only)** AUC
     - **Species-residualised** and **American Crow only** AUC
     - **Strict low-begging** (`call_type_probs['begging'] < 0.20`) subgroup AUC

3. **Primary 3 — Timbre-Free Single-Caw Prosody & Bout Syntax (`prosody_15d + bout_syntax_28d`) on Verified `food_adult` vs. `nonfood_adult`:**
   - **Model & metric:** Exact same verified clips, uploader folds, and `[P(several), snr_db, crow_rms_db, p_begging]` residualisation on zero-MFCC `form43` (`prosody_15d + bout_syntax_28d`), 400 uploader permutations. Pass bar: `AUC >= 0.65` and Holm `p < 0.05`.

### 4. Pre-declared secondaries

- **S1 — Strict `"food here!"` / calling-for-food subset:** Test `food_adult` clips with `calling_before_eating == true` (and separately explicit food-calling/summon-for-food titles) against matched `nonfood_adult` clips (`Perch 2.0`, `BG-subtracted`, `form43`, and `BirdNET isolated caw`).
- **S2 — Alternative audio backbones & call-type shifts:** BirdNET 3 s, **BirdNET isolated centered caw (`0119`)**, **BirdNET BG-subtracted (`0125`)**, `caw_44d`, and existing 5-class call-type head shifts (`alarm call`, `begging`, `rattle`, `song`, `flight call`) + calling intensity (`caw_rate`, `duty_u`).
- **S3 — Within-Archive Perch 2.0, CrowGPT Dual-AR `b4`, and BirdNET (`0102` + `0110`):** Recordist-grouped CV of `food_foraging` vs. `roost + flight` (non-predator adult) AND vs. all adult non-begging (`roost + flight + raptor`) in clean archive audio, plus `0102 -> 0110` out-of-archive Perch 2.0 & CrowGPT `b4` transfer.
- **S4 — Out-of-sample check on Ben's Poe Family kept captures (`field.db`):** Score the frozen archive and video food probes on Ben's kept captures, comparing feeding/foraging/peanut-announcement captures (`#69`, `#94`–`#100`, `#114`–`#115`) against stranger-alarm (`#87`–`#88`, `#113`, `#154`) and non-feeding (`#89`, `#102`–`#103`) captures.

---

## Results (2026-12-06)

**Answer: no — we do not find an acoustically distinct adult "food here" call in either clean audio archives (`0102 + 0110`) or blindly verified feeding videos (`0127`). Every apparent positive signal collapses once crowd size, microphone distance, and background-scene acoustics are controlled.**

Everything above this line was written and frozen before selecting blind sheets, viewing any frames, extracting new Perch embeddings, or running evaluation (pre-registration SHA-256 `62dcbc5d9066…`) and has not been edited. Blind visual labels (`labels.json`, `160` shuffled 16-frame contact sheets coded strictly from frames by 5 blind coders, deduplicated by exact audio hash + center-crop similarity) were frozen (SHA-256 `e1e39e8131ca…`) before GPU Perch 2.0 extraction (`1,721` vectors across `151` clean clips + `26` kept Poe Family captures) and single-shot `eval.py` execution (`results.json`).

### 1. Blind visual verification funnel & distance confound

| Stage | Clips | Notes |
|---|---:|---|
| Shuffled blind 16-frame contact sheets coded (`80` food text / `80` non-food text; `72/80` American Crow each) | **160** | Strictly frame-only, blind to titles, audio, and buckets |
| Excluded: non-clean (`1` visual duplicate, `2` still collages, `2` jump-cuts, `1` cat, `1` non-corvid songbird, `1` netted aviary, `1` wooden crow whistle) | 9 | — |
| Excluded: visually caught hidden `juvenile_begging` (`1`) + hidden `raptor_visible` (`1`) | 2 | — |
| Excluded: food keyword in title but no visible food/feeding (`text_only_no_visual_food`) | 48 | — |
| Excluded: uploader cap (`2` per uploader per class) | 2 | — |
| **Final Domain B verified evaluation set** | **99** | **`43` `food_adult` (`39` uploaders; `33` `calling_before_eating`) vs. `56` `nonfood_adult` (`53` uploaders)** |

**Severe camera-distance skew caught by blind coding:** `33 / 43` (`76.7%`) of verified `food_adult` clips are **`close`** (porch/balcony/railing/bench close-ups; `med SNR = 19.2 dB`), whereas `29 / 56` (`51.8%`) of verified `nonfood_adult` clips are **`far`** (treetops/wires/sky; `med SNR = 10.3 dB`, `+8.9 dB` gap, `p = 0.0003`; `6` close, `21` medium).

### 2. Co-primary results (Holm–Bonferroni corrected family of 3)

| Co-primary test | Sample (uploaders) | Primary Result | Raw `p` | Holm `p` | Verdict |
|---|---:|---|---:|---:|---|
| **P1: Zero-Shot Archive → Video Transfer** (`Perch 2.0`, trained on `0102 + 0110` `food` vs. `roost+flight`, crowd-resid.) | `43 / 56` (`39 / 53` up) | **AUC `0.5839`** (`95% CI: 0.469–0.698`; AmCrow `0.589`; close-dist `0.439`) | `0.1549` | **`0.3098`** | **NULL** *(raw `0.718` was crowd size!)* |
| **P2: Within-Video `food_adult` vs. `nonfood_adult`** (`Perch 2.0`, uploader CV, crowd+SNR+begging resid.) | `43 / 56` (`39 / 53` up) | **AUC `0.7126`** (`0.598–0.805`; raw `0.865`) — **FAILS BG & DISTANCE AUDITS** *(see §3: BG-only CV = **`0.8306`**, AmCrow = `0.594`, close+BG-sub = `0.556`)* | `0.0050` | `0.0150` | **CONFOUNDED (BG/distance leak)** |
| **P3: Timbre-Free Prosody + Bout Syntax (`prosody_15d + bout_28d`)** on verified `food_adult` vs. `nonfood_adult` | `43 / 56` (`39 / 53` up) | **AUC `0.4697`** (`0.358–0.584`; `prosody_15d` `0.544`, `bout_28d` `0.413`, close-only `0.333`) | `0.5985` | **`0.5985`** | **NULL** |

### 3. Confound audits — why naive raw models (`0.72–0.87`) collapse to chance

#### A. Archive food models (`S3` & `P1`) were crowd-size detectors (`0.789` crowd-only)

| Archive Contrast (`0102 + 0110`, American Crow) | `n` (food / neg) | `crowd_only` (`P_sev`) | Perch raw | **Perch crowd-resid.** | **BirdNET crowd-resid.** | **CrowGPT `b4` crowd-resid.** |
|---|---:|---:|---:|---:|---:|---:|
| Pooled `food` vs. `roost + flight` (`0102+0110` CV) | `60 / 156` | **`0.7891`** (`p=0.010`) | `0.6925` | **`0.5143`** (`p=0.422`) | **`0.5938`** (`p=0.070`) | **`0.5444`** (`p=0.246`) |
| Pooled `food` vs. all adult (`roost+flight+raptor`) | `60 / 490` | **`0.7794`** (`p=0.010`) | `0.6967` | `0.6225` (`p=0.037`) | `0.6112` (`p=0.047`) | `0.5929` (`p=0.083`) |
| `0102` only `food` vs. `roost + flight` | `36 / 68` | **`0.8182`** (`p=0.010`) | `0.8117` | `0.6634` (`p=0.043`) | `0.5866` (`p=0.160`) | `0.6078` (`p=0.143`) |
| **Zero-shot `0102 → 0110` (`food` vs. `roost+flight`)** | `24 / 88` | — | — | **`0.3130`** (`p=0.005` inv) | **`0.4214`** (`p=0.241`) | **`0.4635`** (`p=0.588`) |
| **Zero-shot Archive → Video (`P1`)** | `43 / 56` | — | `0.7184` | **`0.5839`** (`p=0.155`) | `0.6221` (`p=0.038`) | — |

Raw Perch 2.0 transferred from archive to video at `0.7184` (`BG-sub 0.733`, `BG-only 0.472`) **solely because `food_foraging` is few-bird calling (`med P_several = 0.027`) whereas `roost` is a multi-bird chorus (`0.789` crowd-only AUC in archives)**. Once `P(several)` is removed, archive `food` vs. `roost + flight` collapses to **`0.514` Perch / `0.544` CrowGPT `b4`**, zero-shot `0102 → 0110` drops to **`0.313–0.464`**, and zero-shot Archive → Video drops to **`0.584` (`p = 0.155`, `0.439` in close-distance clips)**.

#### B. Within-video Perch (`P2`, `0.865` raw / `0.713` resid.) was reading close-porch vs. far-tree background acoustics

| Within-Video Audit (`43` food vs. `56` non-food) | `n` (pos / neg) | AUC (95% CI) | Perm `p` |
|---|---:|---:|---:|
| Nuisance only (`[P_sev, snr_db, crow_rms_db, p_beg]`) | `43 / 56` | **`0.7633`** (`0.667–0.856`) | `0.005` |
| **Crow-free background-only CV (`Perch 2.0`, ZERO crow calls!)** | `43 / 56` | **`0.8306`** (`0.741–0.902`) | `0.0025` |
| **Focal Perch probe scored on crow-free BG windows (`0125` audit)** | `43 / 56` | **`0.7919`** (`0.691–0.878`) | `0.0025` |
| Perch focal residualised (`P2` headline) | `43 / 56` | `0.7126` (`0.598–0.805`) | `0.005` |
| Perch BG-subtracted (`focal - bg`, resid.) | `43 / 56` | `0.6553` (`0.534–0.761`) | `0.032` |
| **Perch `close`-distance matched + BG-subtracted** | `33 / 6` | **`0.5556`** (`0.347–0.838`) | `0.389` |
| **Perch American Crow only (`37 / 53`, resid.)** | `37 / 53` | **`0.5936`** (`0.461–0.707`) | `0.160` |
| BirdNET 3 s resid. / **BirdNET on crow-free BG** / **BirdNET BG-sub** | `43 / 56` | `0.599` / **`0.672`** / **`0.551`** | `0.107` / `0.010` / `0.246` |
| **BirdNET isolated focal caw centered in 3 s zero buffer (`0119` audit)** | `38 / 44` | **`0.4749`** (`0.343–0.605`) | `0.604` |
| Full `caw_44d` (resid.) | `43 / 56` | **`0.4705`** (`0.352–0.587`) | `0.609` |
| Timbre-free `prosody_15d + bout_28d` (`P3`) | `43 / 56` | **`0.4697`** (`0.358–0.584`) | `0.599` |

Crow-free background audio alone separates feeding from non-feeding videos at **`0.8306`** (12 points *higher* than residualised crow calls!), because feeding clips are close-up backyard/porch/deck recordings (`+8.9 dB` SNR) while non-food clips are distant outdoor street/tree/sky scenes. Every vocal-only test — isolated centered caw (`0.475`), `caw_44d` (`0.471`), timbre-free `prosody_15d + bout_28d` (`0.470`), BirdNET BG-subtracted (`0.551`), American Crow Perch (`0.594`), and close-distance BG-subtracted Perch (`0.556`) — sits at chance.

### 4. Secondaries `S1`, `S2`, and `S4`

- **`S1` (Strict `"food here!"` / announcement subsets):**
  - `calling_before_eating == true` (`33 vs 56`): Perch resid. `0.636` (`p = 0.047`), **collapsing to `0.563` (`p = 0.203`) after BG subtraction**, `form43` `0.452`, isolated caw BirdNET `0.460`.
  - Explicit food-call / calling-mates-for-food text (`7 vs 56`): Perch resid. `0.684` (`p = 0.126`), **BG-subtracted `0.475`**, `form43` `0.508`, isolated caw `0.496`.
- **`S2` (5-class call-type shifts):** Across all clips, feeding videos showed higher soft `song` (`0.211` vs `0.096`, `p = 0.0001`), higher `rattle` (`0.096` vs `0.040`, `p = 0.045`), higher `begging` (`0.236` vs `0.094`, `p = 0.025`), lower `alarm call` (`0.697` vs `0.807`, `p = 0.018`), and lower `duty_u` (`0.223` vs `0.325`, `p = 0.027`). Inside `close`-distance clips only (`35 vs 6`, exploratory), `song` (`0.232` vs `0.054`, `p = 0.159`) and `rattle` (`0.110` vs `0.004`, `p = 0.366`) kept the same direction without reaching significance, and `caw_rate` was identical (`1.0` vs `1.0`, `p = 0.866`) — consistent with quiet, intimate vocalizations (`song`, `rattle`) being audible mainly at close porch/feeder range rather than a loud broadcast `"food here!"` caw.
- **`S4` (Ben's Poe Family kept captures, `field.db`, `26` captures):** Comparing Ben's `8` feeding/foraging/peanut-announcement captures (`#69`, `#94`–`#97`, `#100`, `#114`, `#115`) against `7` stranger-alarm / ordinary captures (`#87`, `#88`, `#89`, `#102`, `#103`, `#113`, `#154`): frozen archive food head AUC = **`0.2857`**, frozen video food head AUC = **`0.3393`**. Capture `#69` (*"Oh shit! It's peanut guy!"*, archive logit `-1.372`) scored below stranger alarms `#88` (`+5.847`), `#87` (`+3.005`), and `#154` (`+1.598`).

## Limits

- `close`-distance non-food controls were sparse (`n = 6` vs `33` close food clips), so a subtle difference in **quiet close-range vocalizations** (`rattle` / soft `song` / coos) at a feeder cannot be ruled out with high statistical power — only that there is no distinct loud `"food here!"` caw (`0.475` isolated caw, `0.470` prosody/bout, `0.514` archive Perch crowd-removed).
- Testing quiet close-range feeder vocalizations (`rattle`/`song`/soft calls) without distance or background leakage requires the same **stationary fixed feeder camera + continuous single-mic** setup (`phases/roof-station.md`), contrasting **food present vs. empty feeder** on the exact same perch and microphone.

## What it changed

1. **Closes the search for a general adult `"food here!"` caw across archives and handheld videos:** Together with `0110` (`0.619` crowd-removed), `0119` (audio recruitment null `0.549`), and `0126` (video arrival null), adult crows do **not** appear to use a distinct lexical `"food here"` caw syllable. What earlier raw models (`0.72–0.87`) picked up was **few-bird crowd size** in archives (`0.789` crowd-only) and **close-up porch/feeder mic distance & background acoustics** in videos (`0.831` BG-only).
2. **Leaves one narrow, testable open hypothesis for a fixed feeder station (`phases/roof-station.md`):** Close-up feeding clips did trend higher on **quiet intimate vocalizations** (`song` `0.23` vs `0.05`, `rattle` `0.11` vs `0.004` even within close-ups, `n = 35 vs 6`), which only carry a few metres. Don't ship a "food call" label in CawDex; if tested later, test **food-present vs. empty-perch** on a single fixed feeder mic.
