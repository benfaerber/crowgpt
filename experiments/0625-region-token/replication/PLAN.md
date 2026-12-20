# 0625 · Fresh sample to check the coverage problem

Green Jay, 2026-12-19. Written **after** seeing the first results and
**before** any replication draws. The first sample and [its plan](../PLAN.md)
stand. [The original verdict](../results.json) is insufficient coverage.
Seven of 28 cells had fewer than 100 scored bouts. The smallest had 42
of 512 (unknown on channel-031). Interior West had 89 on that microphone.
Separation on scorable bouts was large, and dropping a setting or ignoring
unknown would be an easy way to overstate it.

## One independent set of random draws

Keep the trained checkpoint, teaching and evaluation people, judges, four
microphone settings, seven requests, sampler, finetuned decoder, definition
of a call, controls, overlap check and analysis fixed. This tests new draws
from the same fitted model. It cannot show how another training run would
turn out.

Draw exactly **2,048 rows per microphone**, 57,344 bouts in all. That
would give 168 in the smallest cell at its observed rate, with room for
a lower rate. Every cell gets the same fourfold increase. New batch seeds
6,260,000 through 6,260,127 inclusive. No replacement, no dropping pins,
no combining with the original sample, no further sample if this misses.
The whole matrix will be drawn before computing any judge scores.

## Same bars

- Require **100 scored in every cell**, including unknown, or report
  insufficient coverage again. Keep the real-call judge requirements
  already checked in [judge.json](../judge.json).
- Primary West/East balanced accuracy at least **60%**, paired 95% lower
  limit above **55%**, positive separation on at least three pins, and
  no memorisation flag. Detectable only if the interval clears 50% but
  the usable bar fails, otherwise null. Keep Pacific Northwest separate.
  Report Interior West against the East and against unknown on their own.
- Six-region balanced accuracy at least **25%**, lower limit above 1/6,
  and no memorisation flag. Show all six predictions by request including
  the unknown row. Use 10,000 within-pin paired row resamples throughout.
- Repeat the chance-for-missing, confident-call and paired quiet-sound
  checks and the teacher sensitivity analysis. Check all generated streams
  against retained training as before. Flag any exact 16-frame full copy
  or 16-frame first-codebook hit rate at least twice the real test rate
  plus a percentage point. Also check full 16-frame copies in augmented
  streams. No second five-codebook rendering is needed to test coverage.

## Practical question for Ben

The first sample suggests channel-015 for Interior West. On that setting
234 of 512 requests lasted at least a second and had an isolated call
whose median BirdNET American Crow score was at least 0.5, the highest
of the four settings. Check that recommendation prospectively. Report
this yield per microphone and how many consecutive non-overlapping sets
of four requests contain at least one such bout. This describes how
often a clip clears a machine check. It gives no human grade or guarantee
of a correct regional label. All four microphones still count equally
in the regional verdict.
