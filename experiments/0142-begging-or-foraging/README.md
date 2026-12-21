# 0142 · Can a begging score separate two juvenile food contexts?

**Promising on this observer's material, with important confounds.**
The American Crow head ranked begging above foraging on nine of ten
Hooded Crow dates with both activities. Tight matching reduced this to
seven of eight. The data cannot tell whether a request will succeed.

[Plan](PLAN.md) · [Results](results.json) · [Matching checks](audit.json) · [Reproduction](../0146-field-check/FINDINGS.md)

Use 0110's unmodified classifier, trained on 66 American Crow begging
examples and 357 other witnessed contexts. Score mean BirdNET embeddings
of three-second chunks including a zero-padded final chunk if at least
1.5 seconds remain. The test includes all sound, even possible background
and adult voices. No calibration or fitting on the test species.

Use May–August notes from the 0139 observer with young tagged. Parse
begging and foraging from the descriptions and hand-code explicit feeding
and refusal from text before inference. Of 155 candidates, 152 remained
after duration, usable-energy and duplicate checks. Labels overlap for
feeding and begging. Some records include multiple birds. Human
identification of begging may depend on the sound itself.

Average scores by date and label. For the unpaired analysis, omit dates
containing both labels. Permute date scores 20,000 times. Use Bayesian
bootstrap weights over dates for 95% intervals. Holm across two contrasts.

| Compared with juvenile foraging | Positive / comparison dates | AUC (95% interval) | Holm p |
|---|---:|---:|---:|
| Begging described | 37 / 10 | .843 (.673–.948) | .0007 |
| Young bird fed | 10 / 20 | .880 (.716–.976) | .0007 |

**Season matters.** Reversing day of year alone gives about .71 and
.81 respectively. Earlier and more dependent fledglings may sound
different. Three refusal dates fell below the minimum for a test against
six fed-and-begging dates. Feeding versus foraging is a different question
from success versus refusal.

## Harder checks

* With both labels on a date, 9/10 favored begging (two-sided sign p=.0215).
  Restricting to juvenile-only tags gave 7/8. In the post-hoc same-date,
  site and recorder-model match, 7/8 favored begging (p=.070). Taking only
  the lowest ID per cell gave 6/8. Same-site and model within seven days
  gave 10/13. For actual feeding this left just three pairs.
* Among descriptions mentioning Q.T. in both groups, 6/6 dates favored
  begging, 5/5 with the exact equipment and site match. This is a small
  series of one youngster. Companions can be audible and the name does
  not identify every vocalizer.
* Repeat one fixed 450 ms high-energy patch three times at normalized
  amplitude. Apply the same procedure to a quieter patch near the 20th
  percentile. On the unpaired begging test these give .89 and .59 AUC.
  Under exact matching the loud patch wins 7/8, the quiet patch 1/8.
  The patches are acoustic controls and can still contain several sounds.

## What changed

Prioritize review of high-scoring sequences. Keep season, caller age,
equipment and background in any validation. Avoid predicting parental
intent or treating the model output as a probability. See 0144 and 0146.
