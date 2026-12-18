# 0533 · Finding the singer in an unfamiliar group

With **five microphones and the positions of the
birds' beaks**, the fixed calibrated rule earns
**1,779 / 2,304** (77.2%) on reserved clips. The
same scoring method at the nominal positions earns
1,314.5 (57.1%). Ties split credit. The rule uses no
caller history, bird name, color or on-body readings.

[Plan](PLAN.md) · [Results](results.json) · [Code](reserved.py)

| Test group | Choices | Nominal | Timing alone | Timing and positions |
|---|---:|---:|---:|---:|
| A | 4 | 54.9% | 74.9% | 74.1% |
| B | 3 | 61.9% | 82.0% | 84.6% |
| C | 4 | 54.3% | 69.3% | 72.9% |

Each group contributes 768 events. All meet the locked
70% and +10 point criteria. Group A actually does
slightly better with timing alone. A simple correction
to predicted relative arrival times accounts for most
of the improvement. Interpretation as a physical clock
or microphone position error is uncertain.

### How to reproduce

Use the [0525](../0525-groups-without-tags/) draw,
holding out the 256 development clips per group used
in [0531](../0531-measuring-the-room/). For each group
take the [0532](../0532-correcting-arrival-times/)
parameters fitted to clear development clips from the
**other two** groups. Use the middle frame for each
candidate's position. For each microphone pair, score
the highest signed phase correlation from 500 to
5,000 Hz within two samples of the expected delay.
Take the mean across the ten pairs. A second
implementation evaluates the phase sum directly on
36 reserved clips. Maximum discrepancy is below
4 × 10⁻¹⁶. Run `python run.py` after 0526 and 0531–32.

| Variation | Score |
|---|---:|
| Uniform choice | 27.8% |
| Random reassignment of scores | 28.6% |
| Nearest to loudest microphone | 37.0% |
| Calibrated but ±20 samples | 47.3% |
| Calibrated side pair only | 56.2% |
| Calibrated, interpolate at expected delay | 72.0% |
| Timing alone, ±2 | 75.4% |
| Both corrections, ±2 | 77.2% |

### Where it goes wrong

* Under 100 mm to another beak the score is 123.5/220
  (56.1%). Otherwise it is 1,655.5/2,084 (79.4%).
* In clips with over 10 ms clear it is 1,689/2,176.
  When another bird shares at least 20 ms it is
  71.5/106. Of these, 104 have a two-bird tag check
  in [0526](../0526-the-same-waveform/). Where both
  tags outrank the others the score is 67/95.
* Improvement is positive on all 16 dates. Omit any date
  from its group and the remaining gain is at least
  16.4 points. On the last date in A the score still
  falls to 4/24. All 559 main labels from that date
  name bird 0. [0537](../0537-one-name-all-day/) tests
  this anomaly. C has one unrepresented target and
  another with just ten reserved calls. Per-bird scores,
  including zero support, are in the results.

The clips share recordings and equipment. All groups
informed development choices and the tracks were already
studied. The calibration itself excludes the test birds.
The independent comparison here is against our own
matched nominal rule. Other protocols have different
coverage and splits.

**What changed.** Correct relative timing before widening
the delay window. Keep the large within-day failure and
rare callers visible when assessing a larger sample.
