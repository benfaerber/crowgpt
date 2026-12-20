# 0628 · Carrion and Hooded Crows across the European hybrid zone

**No sharp vocal barrier exists at the Elbe–Alpine hybrid zone — but fixing a 2× pitch-octave artifact uncovered a real −0.94 st/10° East pitch cline inside continental Carrion Crows.** Across **1,000 independent European recordists** (**602 Carrion Crow**, **398 Hooded Crow**; 1,433 usable recordings), the pre-registered model-free comparison showed virtually identical duration (**368.8 vs. 368.4 ms**, *p* = 0.970), spectral balance (**−8.88 vs. −8.84 dB**, *p* = 0.927), roughness (**6.36 vs. 6.04 dB**, *p* = 0.122), a near-chance 6-feature classifier (**AUC 0.531**, *p* = 0.094; Xeno-canto **0.486**), and **zero distance-matched step** across the hybrid zone (5,026 cross-species vs. 21,310 same-species pairs 50–350 km apart: acoustic distance **1.268 vs. 1.281**, *p* = 0.667).

An exploratory check then caught why raw cepstral pitch looked flat: the `180–980 Hz` ceiling let **34.6% of Carrion** and **41.7% of Hooded** recordings jump to the 2× harmonic (`≥ 650 Hz`). Folding those harmonics back (`f/2` when `≥ 650 Hz`, keeping all 1,000 recordists) revealed that **Hooded Crows average −0.73 semitones lower than Carrion Crows** (`394.3 vs. 411.4 Hz`, *p* = 0.0006; Xeno-canto **−0.70 st**, *p* = 0.031; other archives **−0.75 st**, *p* = 0.0056) — driven **not by a species step at the hybrid zone**, but by a **west-to-east pitch cline inside continental Carrion Crow** (**−0.94 st per 10° East**, *n* = 444, *p* = 0.0002), with France/Iberia (**421.9 Hz**) sitting higher than both Germany (**407.4 Hz**, *p* = 0.028) and the UK (**401.3 Hz**, *p* = 0.0064), while Hooded Crow is flat across its range (**−0.04 st/10°E**, *p* = 0.847).

[Plan](PLAN.md) · [Pre-registered results](results.json) · [Exploratory pitch check](exploratory.json)

## 1. Pre-registered comparison (model-free, 1,000 recordists)

| Feature (Hooded − Carrion) | Carrion (`n`=602) | Hooded (`n`=398) | Difference (95% CI) | Perm *p* |
|---|---:|---:|---:|---:|
| Duration (ms) | 368.8 | 368.4 | −0.4 (−18.6..+18.4) | 0.970 |
| FWHM (ms) | 282.6 | 288.3 | +5.8 (−11.5..+22.9) | 0.502 |
| Roughness / harmonic contrast (dB) | 6.36 | 6.04 | −0.32 (−0.72..+0.10) | 0.122 |
| Spectral centroid (Hz) | 1,753 | 1,712 | −41 (−88..+6) | 0.085 |
| Low/mid ratio (dB) | −8.88 | −8.84 | +0.05 (−0.88..+0.96) | 0.927 |
| Raw cepstral pitch (180–980 Hz, st) | +2.95 | +3.11 | +0.15 (−0.74..+1.09) | 0.736 |
| **6-feature classifier AUC** | — | — | **0.531** (0.492–0.565) | 0.094 |
| **Hybrid-zone step (50–350 km)** | same 1.281 | cross 1.268 | −0.012 | 0.667 |

## 2. Exploratory finding: octave-folded pitch & the Western Europe cline

Because European crows call ~200 Hz lower than American Crows (~370–420 Hz vs. ~610–655 Hz), a 980 Hz ceiling invited 2× harmonic jumps. Folding `≥ 650 Hz` by `/2` (and independently checking the unfolded `< 650 Hz` core) gave:

| Comparison (exploratory, octave-folded) | Group A (`n`, Hz) | Group B (`n`, Hz) | B − A (st, 95% CI) | Perm *p* |
|---|---|---|---|---:|
| Hooded vs. Carrion (all 1,000 people) | 602 (411.4 Hz) | 398 (394.3 Hz) | **−0.73** (−1.17..−0.30) | **0.0006** |
| Hooded vs. Carrion (Xeno-canto only) | 204 (407.0 Hz) | 136 (390.8 Hz) | **−0.70** (−1.33..−0.07) | 0.031 |
| Hooded vs. Carrion (other archives only) | 398 (413.6 Hz) | 262 (396.2 Hz) | **−0.75** (−1.32..−0.19) | 0.0056 |
| Unfolded `< 650 Hz` core (all archives) | 432 (400.2 Hz) | 251 (373.4 Hz) | **−1.20** (−1.78..−0.59) | **0.0002** |
| Continental Carrion longitude slope (`n`=444) | — | — | **−0.94 st / 10°E** (−1.37..−0.51) | **0.0002** |
| Continental Hooded longitude slope (`n`=379) | — | — | −0.04 st / 10°E (−0.47..+0.40) | 0.847 |
| UK vs. France/Iberia Carrion | 235 (421.9 Hz) | 158 (401.3 Hz) | **−0.86** (−1.48..−0.25) | **0.0064** |
| UK vs. Germany Carrion | 209 (407.4 Hz) | 158 (401.3 Hz) | −0.26 (−0.87..+0.33) | 0.401 |

In a joint continental regression (`n` = 823 recordists), longitude retained **−0.39 st per 10° East** (95% CI −0.76 to −0.04), while the species term (Hooded vs. Carrion) shrank to **−0.20 st** (CI −0.81 to +0.43, indistinguishable from zero).

## Caveats

- The octave-folding pitch result is **exploratory** (discovered after seeing the 650 Hz bimodality). It needs a pre-registered re-extraction with a dedicated `180–620 Hz` European-crow pitch meter (or YIN/autocorrelation cross-check) before being treated as settled.
- No BirdNET embedding classifier was run here because BirdNET trains separate Carrion Crow and Hooded Crow species heads, which would create circular species supervision.

**What changed.** Carrion and Hooded Crows do not show a sharp acoustic wall at the Elbe–Alpine hybrid zone, consistent with genome-wide gene flow outside their plumage island. Any future European crow pitch measurement must cap its search below ~620 Hz (not 980 Hz); the France/Iberia vs. UK/Germany/East cline is a real lead worth pre-registering with a second pitch estimator.
