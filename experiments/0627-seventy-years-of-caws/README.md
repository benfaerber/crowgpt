# 0627 · Seventy years of American Crow calls (1948–2026)

**No 70-year pitch, roughness, or duration drift survived gear and SNR controls — and the West–East accent was already present decades ago.** Across **2,460 usable recordings** band-limited to a common archival passband (**350–4,200 Hz**), Eastern American Crows showed no reliable cepstral pitch change between `1948–1999` and `2016–2026` (**+0.72 semitones**, 95% CI −0.37 to +1.90, *p* = 0.215; inside Macaulay Library alone: **+0.27 semitones**, *p* = 0.702), no roughness change once SNR-matched (**−0.06 dB**, *p* = 0.933), and no duration change. Meanwhile, the **West-vs-East accent** was already full-strength before the modern smartphone boom: in `1948–2015` (54 Western vs. 115 Eastern recordists), Western crows called **−1.86 semitones lower** (*p* = 0.0088) and **−2.06 dB rougher** (*p* = 0.0004), and even in `1948–2004` alone (12 vs. 40 recordists) Western crows were already **−2.12 dB rougher** (*p* = 0.041).

[Plan](PLAN.md) · [Results](results.json)

## 1. The recording-era trap we caught

Historical ornithologists (`1948–1999`) used parabolic reflectors and directional tape gear, giving **34.8 dB** average call SNR (**36.8 dB** inside Macaulay Library) versus **23.5 dB** in `2016–2026` citizen-science recordings (**−11.4 dB** drop, *p* = 0.0002).

That 11 dB SNR drop fooled the comb pitch tracker:

| East (`2016–2026` minus `1948–1999`, person-averaged) | People (old / mod) | Cepstral pitch (st) | Comb pitch (st) | Roughness (dB) | FWHM (ms) | SNR (dB) |
|---|---:|---:|---:|---:|---:|---:|
| All archives | 39 / 530 | +0.72 (−0.37..+1.90, *p*=.215) | **+2.39** (*p*=.0002) | −0.86 (*p*=.100) | −4.8 (*p*=.627) | **−11.4** (*p*=.0002) |
| Macaulay Library only | 25 / 323 | +0.27 (−1.03..+1.74, *p*=.702) | **+2.99** (*p*=.0004) | −0.50 (*p*=.395) | −7.6 (*p*=.559) | **−12.9** (*p*=.0002) |
| SNR-matched (16–30 dB) | 18 / 336 | +0.65 (−1.01..+2.62, *p*=.467) | — | **−0.06** (*p*=.933) | −20.1 (*p*=.181) | −2.1 (*p*=.020) |
| Noise-injection stress test (`n` = 69 modern clips) | — | **+0.08** (median 0.00) | **+0.59** (SE 0.26) | **−0.42** (SE 0.14) | +2.0 (SE 3.6) | −1.4 |

Adding just 1.4 dB of real `1948–1989` quiet background noise to modern recordings pushed comb pitch **up by +0.59 semitones** and roughness **down by −0.42 dB**, while leaving cepstral pitch invariant (median shift 0.00 st). An un-controlled comb tracker would have manufactured a fake "+2.4 semitone urbanization shift".

## 2. Historical stability of the West–East accent

| Era | People (East / West) | Cepstral pitch (West − East, st) | Comb pitch (West − East, st) | Roughness (West − East, dB) |
|---|---:|---:|---:|---:|
| `1948–2004` | 40 / 12 | +0.64 (−1.17..+2.59, *p*=.622) | −0.85 (−2.99..+1.07, *p*=.530) | **−2.12** (−3.82..−0.28, *p*=.041) |
| `1948–2015` | 115 / 54 | **−1.86** (−3.41..−0.40, *p*=.0088) | **−2.09** (−3.47..−0.72, *p*=.0026) | **−2.06** (−2.91..−1.21, *p*=.0004) |
| `2005–2015` | 78 / 43 | **−2.58** (−4.46..−0.75, *p*=.0050) | **−2.55** (−4.21..−0.88, *p*=.0040) | **−1.99** (−2.99..−0.99, *p*=.0004) |
| `2016–2026` | 530 / 530 | **−1.98** (−2.46..−1.51, *p*=.0002) | **−1.71** (−2.19..−1.23, *p*=.0002) | **−1.56** (−1.90..−1.22, *p*=.0002) |

## Caveats

- Only **12 Western recordists** survive from `1948–2004`, so pre-2005 Western pitch has a wide ±2-semitone confidence interval; the roughness gap is already visible even at `n` = 12, and both pitch and roughness are clear across `1948–2015`.
- The continuous slope across all East recordists (`n` = 662) shows a modest **+0.25 st/decade** (*p* = 0.029) in cepstral pitch across archives, which shrinks to **+0.27 st** total (*p* = 0.70) inside Macaulay Library alone — indicating archive composition and SNR rather than biological drift.

**What changed.** Retire any comb-tracker comparison across recording eras (SNR drives a large upward comb bias). Treat the West–East accent as stable across decades rather than a modern citizen-science artifact; keep cepstral spacing as the default cross-era pitch estimator.
