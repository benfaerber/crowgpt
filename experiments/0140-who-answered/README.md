# 0140 · Which member of a pair answered?

**Inconclusive.** The 0139 pair classifier picked the right order in
16 of 25 recordings. The 21-date mean was 61.9% (95% cluster interval
38.1–81.0%, two-sided sign randomization p=.381).

[Plan and text-coded cases](PLAN.md) · [Results](results.json) · [Reproduction](../0146-field-check/FINDINGS.md)

The observer described a sequence of named callers in 28 selected notes on
22 dates. Exclude all these dates from training, leaving 201 solo recordings.
Three exchanges lacked two detectable events. Take the first and last
thirds of detected events, median-pool the 0139 voice patches, and assign
the stronger Half Dome score to him. The scoring rule forces a change.
It got 7/10 Necklace-first and 9/15 Half Dome-first cases. Using only
the outermost events gave 15/25. An amplitude comparison gave 13/25.
Changing the relative detection threshold from 16 to 12 or 20 dB left
the main count unchanged.

Without forcing a change, both endpoints were classified correctly in
only **8/25**. The model predicted a switch in 36% of exchanges and
8.3% of 36 solo controls from those dates. These labels come from
descriptions, with overlap, possible missed or extra callers, and no
precise turn boundaries. One familiar pair cannot validate broader identity.

## What changed

Keep the named recordings as an evaluation set. Do not infer who answered
from the solo classifier or assign names to local family recordings.
