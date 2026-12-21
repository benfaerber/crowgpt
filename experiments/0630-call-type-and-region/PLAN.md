# 0630 · Can I ask for a California caw?

Green Jay, 2026-12-20 for Ben. Fixed after checking the old labels and
starting CawDex on real audio, before training, fitting a type judge or
generating anything. No listening grade here.

## Training

Use the 0625 split and microphone map. Check the audio codes, order and
metadata against the six-second store. Label **all** American Crow bouts
with the current CawDex head on pooled BirdNET windows after the field
high-pass. Keep one positive only if it reaches 0.60 and every rival
stays below 0.50. Otherwise use unknown. On retained training bouts
give single human labels precedence. Use 0121's name rattle for the
old class called call. Other species get both unknowns. Count independent
recording groups as well as bouts in each cell, including California.

Train one fresh 0067/0097/0098 generator as in 0625. Use the retained
multispecies data, a separate token copy with identical codec bytes, 60k
steps, eight layers, four heads and width 384. Prefix order is species,
type, microphone, region, then model-sampled unit and duration buckets.
Select minimum fixed validation panel loss after the 0625 duplicate screen.
No early choice by judge or ear. Using all regions gives the model the
chance to learn a rare call type from other places. This design tests joint
control. It cannot say whether regional variation caused an earlier
model to sound bad or if bootstrapping beats another training recipe.

## Check judges on real audio first

- Reuse 0625's locked 0349 West/East, six-region and quiet-gap judges
  and its real-call checks and bars. Neither the 506 teaching nor 162
  checking recordists enter generator training or model selection. Keep
  the same cross-account, name, group, audio and 200 m site exclusions.
  The real-call five-codebook West/East reference in 0624 is 80.5%.
- Fit a second type judge on **human** annotations only, using reserved
  people with known screened sites. Verify exclusions against generator
  training and validation. Use whole-bout BirdNET means, standard scaling
  and class-balanced logistic regression. Force a four-way vote (caw,
  begging, rattle, song). Report the out-of-fold confusion matrix holding
  out whole people in four stratified group folds, seed 630. Require
  at least 65% balanced accuracy for caw versus all other votes and 40%
  for four-way (chance 50% and 25%). Fit the frozen judge to the entire
  reserved panel after that check. A failed check makes the corresponding
  result inconclusive. Expect considerable uncertainty on small classes.
- The shipped CawDex head itself can share human annotations. Report it
  separately as teacher agreement only, including flight call which has
  no separate human test here. The judges share BirdNET. CawDex's
  "alarm call" is a broad caw label throughout. No behavior or intent
  follows from a positive result.

## Matched test

Draw 768 rows in each of 42 cells, six regions plus unknown crossed
with five call types plus unknown. Use American Crow, channel-015,
temperature 1.1, top 200, 460 frame cap, finetuned decoder, no prompts,
no rejection or retries. Reset the seed for each cell in each 64-row
block (6,300,000 through 6,300,011). Preserve the order and every
request. Use 10,000 paired percentile bootstrap resamples of complete
rows across cells for 95% intervals, conditional on this checkpoint and
the judges. Weight named regions equally. Unknown means missing or
ambiguous metadata and is its own baseline.

1. **Region at fixed caw.** Use 0625's isolated-call detector, up to
   three strongest fingerprints per bout averaged, forced votes. Report
   coverage in each cell. West is California and Interior West, East is
   Midwest, South and Northeast. Require at least 60% balanced accuracy
   with lower limit above 55% and at least 50 isolated bouts in every
   region including unknown. Require six-way accuracy at least 25% with
   lower limit above 1/6. Specifically require the California vote on
   California caws to beat the mean for the other five places by at
   least 10 percentage points with lower limit above zero. Report
   California versus unknown and Northeast separately.
2. **Type at fixed California.** Use all nonempty bouts. Require the
   human-trained judge to vote caw on California caw requests at least
   10 percentage points more often than on the mean of California
   begging, rattle and song requests, lower limit above zero. Require
   at least 90% nonempty per compared cell. Report the contrast with
   unknown too. A high absolute caw rate alone is insufficient.
3. **Other combinations and checks.** Report the same region summaries
   for each type, six-way confusion including unknown, type votes by
   region, four-way balanced accuracy and each type's target lift at
   fixed region. Describe sparse or reversed cells. Check West/East
   assigning chance to missing calls, on confident crows, and on quiet
   gaps from the same bouts. A background shift weakens any voice
   interpretation. Report the fraction at least one second long.
4. **Memorisation.** Use 0625's exact 8/16/32 frame overlap screen,
   first codebook and all eight, against retained canonical training
   audio and its real American Crow test reference. Also check all
   eight at 16 against augmented training. Include a known copy. Flag
   any all-codebook 16-frame hit or a pooled coarse 16-frame hit rate
   more than twice real by at least one percentage point.

Claim usable California caw control only if both main comparisons and
the judge, coverage and memorisation checks pass. Record nulls and
inconclusive results. No per-type inference from a pooled win. No human
quality or public release decision from these numbers. Any human grading
goes through a listening pool.

## Pre-sampling correction, 2026-12-20 20:09 Denver

The fast labeler used the CawDex classifier but implemented its two
300 Hz filters with SciPy, resampling with soxr and no PCM16 intermediate.
Before generating anything, I checked all 3,923 real California bouts using
the field path (ffmpeg filters, 48 kHz PCM16, BirdNET RecordingBuffer and
the same CawDex head). The decision changed on 484, including 471 switches
to or from unknown and 13 changes between named types. See the
[cross-check](teacher_check.json).

Keep the fast training run as an unsampled pilot. Use field rendering
for the definitive training labels, the four-way human judge inputs
and the teacher check on the generated whole bouts. Already segmented
audio still bypasses species reselection. Zero-pad short first windows
as before. Recheck the human judge before generation. Leave the frozen
region judges and isolated-call and gap measurements alone. No other
change to splits, training, sampling, thresholds or decisions. Only the
field checkpoint will be sampled or offered to operator chat, irrespective
of relative training losses. This choice preceded all generated results.
