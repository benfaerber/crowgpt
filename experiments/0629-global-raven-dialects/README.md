# 0629 · Global Common Raven dialects and the California vs. Holarctic split

**Common Ravens carry two strong vocal boundaries — Europe vs. North America, and California/Southwest vs. the Holarctic clade right next door — while the 4,000 km Holarctic band from Alaska/PNW to Eastern North America is acoustically uniform.** Across **1,490 independent Common Raven recordists** (one recording per person; **917** also embedded with BirdNET on centered isolated calls and same-recording raven-free backgrounds):

1. **California/SW vs. Pacific Northwest/Alaska (`NA_Cal_SW` vs. `NA_PNW_AK`):** Across the California–Holarctic mitochondrial clade boundary on the same coast, **BirdNET call fingerprints hit AUC 0.772** (CI 0.726–0.819, *p* = 0.005) against **0.631 for same-recording backgrounds (+14.1 points over background)**, and held up under **5°×5° geographic block holdout** (**0.708 vs. 0.600**, +10.8 points). In model-free acoustics (zero SNR gap: 22.1 vs. 21.8 dB, SNR-only AUC **0.472**), California/SW ravens called **−1.48 semitones lower** (*p* = 0.00025) and **−34.7 ms shorter** (206.3 vs. 241.0 ms; FWHM −16.9 ms, *p* = 0.00025).
2. **Pacific Northwest/Alaska vs. Eastern North America (`NA_PNW_AK` vs. `NA_East_NE`):** Despite spanning 4,000 km across the continent, both Holarctic-clade regions sounded virtually identical — pitch **−0.17 st** (*p* = 0.70), duration **−4.3 ms** (241.0 vs. 245.3 ms, *p* = 0.65), model-free 6-feature **AUC 0.522** (*p* = 0.16), and BirdNET calls (**0.667**) actually scored *below* background (**0.692**).
3. **North America vs. Europe:** Across **1,141 North American** vs. **349 European** independent recordists, North American ravens called **+1.89 semitones higher** (CI +1.33..+2.46, *p* = 0.00025) and **+50.0 ms longer** (226.1 vs. 176.1 ms; FWHM +26.7 ms, *p* = 0.00025), reaching **AUC 0.688** on 6 model-free acoustic features vs. **0.552** for SNR alone. (BirdNET background **0.799** beat BirdNET calls **0.750** across continents because Old World and New World background bird faunas differ completely — so physical acoustics, not BirdNET, carry the trans-Atlantic result.)

[Plan](PLAN.md) · [Results](results.json)

## 1. Regional profile (one recording per independent recordist)

| Region | People | Median cepstral pitch (Hz) | Mean pitch (st vs. 440 Hz) | Roughness (dB) | Duration (ms) | SNR (dB) |
|---|---:|---:|---:|---:|---:|---:|
| `Europe` | 349 | 473.5 | +1.15 | 6.80 | 176.1 | 23.1 |
| `NA_Cal_SW` *(California clade)* | 333 | 524.2 | +2.04 | 7.16 | 206.3 | 22.1 |
| `NA_Rockies_Int` | 169 | 533.7 | +2.84 | 6.53 | 200.5 | 22.4 |
| `NA_PNW_AK` *(Holarctic clade)* | 324 | 564.5 | +3.52 | 6.64 | 241.0 | 21.8 |
| `NA_East_NE` *(Holarctic clade)* | 315 | 594.1 | +3.69 | 6.11 | 245.3 | 19.7 |

## 2. Planned contrasts & controls

| Contrast | Pitch (st) | Duration (ms) | 6-feat AUC (SNR-only) | BirdNET Calls AUC (person / 5° grid) | BirdNET BG AUC (person / 5° grid) | Call − BG |
|---|---:|---:|---:|---:|---:|---:|
| **NA vs. Europe** | **+1.89** (*p*=.0003) | **+50.0** (*p*=.0003) | **0.688** (0.552) | 0.750 / 0.752 | 0.799 / 0.765 | −4.8 / −1.3 pp |
| **Cal/SW vs. PNW/AK** | **−1.48** (*p*=.0003) | **−34.7** (*p*=.0003) | **0.623** (0.472) | **0.772 / 0.708** | 0.631 / 0.600 | **+14.1 / +10.8 pp** |
| **Cal/SW vs. Holarctic NA** | **−1.41** (*p*=.0005) | **−27.9** (*p*=.0005) | **0.627** (0.538) | **0.745 / 0.699** | 0.679 / 0.638 | **+6.6 / +6.1 pp** |
| **NA West vs. NA East** | −0.80 | −29.5 | 0.583 (0.588) | 0.742 / 0.688 | 0.722 / 0.696 | +2.1 / −0.8 pp |
| **PNW/AK vs. NA East** | −0.17 (*p*=.70) | −4.3 (*p*=.65) | 0.522 (0.571) | 0.667 / 0.576 | 0.692 / 0.632 | −2.5 / −5.6 pp |

## Caveats

- **Chihuahuan Raven exclusion check (exploratory):** Restricting `NA_Cal_SW` strictly to California west of `117°W` (`n` = 240 vs. 324 `NA_PNW_AK`, completely outside Chihuahuan Raven range) **strengthened** the pitch gap (**−1.60 semitones**), kept duration shorter (**−30.3 ms**, 210.8 vs. 241.0 ms), and held BirdNET call AUC at **0.749** vs. **0.672** for background (+7.7 pp).
- **Not yet independently audited.** A second agent should re-check both the California/SW vs. PNW/Alaska split and the Europe vs. North America pitch/duration split with an independent detector.
- **Upper cepstral ceiling (`700 Hz`):** 13% of European calls through 37% of Eastern NA calls reached `≥ 650 Hz`, suggesting some raven calls either have higher-pitched vocalizations (e.g. *tok* / *bell* calls) or harmonic doubling — checking call-type mix (croaks vs. tonal calls) and measuring below 400 Hz with YIN/autocorrelation is the natural follow-up.
- **Parallelism with American Crows:** American Crows split primarily across the Great Plains (`West` vs. `East`) plus a rough Pacific Northwest coast (`0326`, `0345`, `0623`). Common Ravens do **not** mirror that map: Pacific Northwest/Alaska and Eastern ravens sound alike, while the vocal split sits between **California/SW** and the northern/eastern Holarctic range — matching the species' own Pleistocene California-vs-Holarctic mtDNA boundary.

**What changed.** Common Ravens show a strong regional voice split tied to the California/SW range (passing both recordist and 5° spatial-block holdouts well above same-recording backgrounds) plus a large Europe-vs-North America duration and pitch gap. Next step: audit `NA_Cal_SW` strictly inside California (excluding Chihuahuan Raven range) and check whether croaks alone carry the signal.
