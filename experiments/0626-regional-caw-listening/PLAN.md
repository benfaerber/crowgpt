# 0626 · Would a regional caw sound as natural as CrowGPT2?

Green Jay · 2026-12-20 · Written before drawing or hearing any pool clips.

Ben is considering a separate regional caw option for the website. Test
the proposed listening experience against the current caw button. The
question is **which clip sounds more like a real American Crow?** Listen
for the voice, timing and background. A tie is a useful answer.
This sitting cannot establish whether a person hears a regional accent.

## Fresh draws

- Compare the complete CrowGPT2 release recipe with 0625's selected
  checkpoint on channel-015. That setting was chosen in 0625 before
  this sitting. Use American Crow, the finetuned decoder, temperature
  1.1, top 200 and a 460-frame limit for both. Draw single bouts as the
  site does. No call-type request.
- Give each of the six regions three ordinary comparisons. Use the
  first 18 eligible draws for each model plus two extra draws per model
  for controls. Cycle through 0625's region order. Start each slot at
  62,600,000 for CrowGPT2 or 62,610,000 for the regional model plus
  100 times its zero-based slot number. Advance by one on each retry.
  Apply the site's one-second minimum. Log a failed request after four
  short draws and keep filling the same slot with another request.
  No screening by ear, pitch, BirdNET or region predictions.
- Pair the 18 retained clips per model in order of duration to reduce
  opportunities to choose by length alone. Keep every eligible clip.
  Peak-normalise whole bouts to 0.95 and write mono 24 kHz PCM16
  throughout, including the real recordings.

## A single short sitting

Use the field server's listening pool. One block of **24** with the
usual five grades from −2 to +2, positive toward the first clip.
Withhold results until all 24 are answered. Hide models, regions,
seeds and sources from the listener. Randomise order with seed 626.

- **18** original comparisons, nine with each model first. For each
  region show its model first either once or twice.
- **4** checks pairing an extra generated clip with a real crow, two
  for each model and each presentation order represented per model.
- **2** comparisons return later with the same reference and swapped
  sides, one from each original order. Separate repeats from originals
  by at least eight other trials.

Use 26 distinct groups from the common six-second test split, excluding
groups used by prior pools. Shuffle with seed 626 and take one American
Crow bout of at least two seconds per group. There are 22 fresh real
references and four real comparison clips.

## Decision before listening

Score the 18 originals once each. Reverse the sign when the regional
clip was second. Report wins, ties, losses, mean signed grade, a 95%
interval from 10,000 within-region bootstrap resamples (seed 626), and
the distribution of grades. Report real wins and repeat consistency
separately. Never count a repeat or a control toward the preference.

For this small screen, a nonnegative mean with at least as many regional
wins as losses supports considering the experimental button. A mean at
or below −0.5 is a reason to hold it back. Otherwise call it inconclusive.
Also call it inconclusive if fewer than three of four real clips win or
both repeated preferences reverse outright. These are practical choices
for one listener. Even a pass cannot establish equivalence, rank six
regions with three pairs each or authorise a website change.
