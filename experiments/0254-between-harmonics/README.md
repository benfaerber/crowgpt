# 0254 · A measurable contrast between the main bands

**A four-band measurement ranks a human-labeled begging sound
above other calls from the same file .701 of the time.** The
95% interval is .508–.879 across 15 contributors. This is an
acoustic correlate. The sound itself can influence human labels.

[Plan](PLAN.md) · [Rule chosen on marked birds](LOCK.md) ·
[Results](results.json) · [Video transfer](../0255-visible-call-change/README.md)
· [Local examples](../0264-crow-notebook/README.md)

## Measurement

0251 found that a narrow search for periodicity could return
half the spacing seen in a spectrogram. There was a striking
difference in the visibility of bands between the main peaks.
Use the original 450 ms loud patches from 0237 and 0242.
Downsample to 12 kHz. Estimate power on 32 ms Hann frames
every 10 ms, with 10 Hz bins. Fit an upper spacing of 470–900 Hz
at 5 Hz increments, scoring sharpness on its first five integer
multiples. Estimate the energy at 1.5, 2.5, 3.5 and 4.5 times
this spacing. Compare each to the neighboring quarter multiples
on both sides and separately compare the two main peaks to those
same reference frequencies. Clip each contrast to ±18 dB before
taking means. Score the fraction of frames with both means above
3 dB, weighted by amplitude relative to the loudest frame with a
−70 dB floor. Every window gets a score. No learned features,
calendar, caller ID or file context enters this rule.

## Development and verification

In synthetic spectra at 36 spacings from 510 to 860 Hz the
estimated spacing was within 15 Hz for all 36 clean regular
sounds, including when intermediate components were added.
The median score changed from 0 to 1. With a 50 Hz modulation
of instantaneous frequency and 45 Hz excursion, the same
contrast held. Noise alone gave .084. Two signals spaced at
620 and 310 Hz gave **1.0**. A second independent signal at
757 Hz degraded spacing recovery to 20/36. One naturally lower
fundamental could produce the same layout. This measurement
does not resolve source count, physiological mechanism or
the animal's perceived pitch.

On the 0236 marked juvenile development files there were 32
positive and 44 other examples with a same-bird, same-day
comparison. After looking at 15 features we selected this
fraction. Its rank was .844 (five birds higher, one tie).
Among all juvenile files without matching, rank was .849.
Comparing begging to ordinary caws alone left only three
bird-days. Duration and other sound features are also strong.

## Separate audio labels

The fixed comparison has 28 positive and 107 other calling
seconds in 15 mixed recordings, with all 448 possible
within-file pairs. Average ranks within file and then within
contributor. 11 of 15 contributors favored the score. An exact
one-sided sign flip on rank deviations gives p = .0316.
The sign count alone gives p = .0592. Results are nominal
within this series of experiments. The sound labels and files
were already used for other comparisons.

| Comparison in same file | Contributor groups | Rank |
|---|---:|---:|
| All eligible | 15 | .701 |
| Same age code | 6 | .705 |
| Age and count codes fixed | 5 | .696 |
| Count code 1 | 9 | .713 |
| Same quality code | 14 | .680 |
| Exclude additional call labels on positives | 10 | .633 |
| Within 1 dB | 4 | .625 |
| Width within 50 ms | 10 | .853 |
| Main band contrast within 2 dB | 11 | .764 |
| Generic crow score within 1 unit | 8 | .642 |
| Within 3 dB and width within 50 ms | 7 | .629 |

The raw rank across all reviewed calls was .819 and against
background .876. In the 15 mixed files, level gave .562, duration
proxy .650 and the reviewed classifier .692. Classifier scores
here exclude the current contributor hash fold, one of five.
No assertion of superiority. Age code is supplied by the reviewer
and can be inferred from the call.

Use the representation environment after 0237 and 0242. Run
`archive.py` and `run.py`. Every newly decoded patch is checked
against its original SHA-256, including those from an input that
elicits a decoder warning. Further temporal and frequency controls
are in 0255.

**What changed.** Keep this directly inspectable feature for
behavioral testing. Do not assign a unique vocal mechanism or
an English gloss to a pattern of peaks.
