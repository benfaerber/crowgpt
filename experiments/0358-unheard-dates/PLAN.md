# 0358 · Locked evaluation on ten more dates

## Scope

Use **every** 2020 and 2022 recording on any calendar date absent
from the original 24 files of 0356. This adds 11 files from ten days,
seven in A and three in B. Three remaining recordings share a date
with development and stay out. No 2021 audio. Freeze the file list,
the training material, the models and the evaluation below before
measuring this additional audio. Files were selected for the original
cache based on availability, size and annotation density, so these
new files could be systematically different.

The roster, all observer labels and overall counts are already known.
0340 used the **labels** from all these dates. There are 1,828 named
non-song calls and 255 reference changes in the new recordings, with
only seven documented mate changes in B. This tests application to
previously unheard recordings of the same individuals. It cannot
confirm a biological hypothesis independently, validate labels against
another observer, or establish transfer to a new flock.

## Two questions

1. **Unmarked continuous audio.** Run the four frozen 0356 models and
   average their frame probabilities before finding proposals. Use
   the original settings and enrol only from 0343. Use the 0357
   screen with a single last fit to all development predictions and
   answers. Keep the .5 threshold. As in 0357, seek more than half
   the nominations with both exact names and recover at least 5% of
   all 255 changes, pooled. Report per-colony and day breakdowns, all
   misses, mate results, the product rule and the within-date top
   tenth. Report the original 0356 relationship ranking separately,
   including on errors. Identification takes precedence over graph
   rank. Inspect group errors with the existing 0363 rules, leaving
   the main score unchanged.
2. **Given an overlapping interval.** Select every 0361-eligible marked
   group (two clear names, 160–2,000 ms, 50 ms clear each side).
   Average the four frozen 0362 sigmoid outputs per colony for each
   training condition. Keep the top two names. Compare the mixed
   listener with the single-call listener and 0361's broad logistic
   classifier trained on all 0343 calls from this colony. Use the
   same exact-pair metric, averaging days equally among dates having
   at least one eligible clip. Seek 0362's criterion again, a gain
   of at least five points over each comparator, a positive lower
   95% paired date bootstrap bound against both and a positive gain
   in both colonies. Repeat the within-day tag shuffle, shared-voice
   swaps, subsets and top-quarter check. Report counts, days with no
   eligible clips and limits from few dates or unrepresented pairs.

We evaluate both tasks regardless of which one succeeds. The two
success criteria concern different capabilities. We will not select a
model on these files then reuse them as its independent confirmation.
Both date intervals describe sampling variability conditional on
these training runs, birds and observers.

Use all channels for the 0356 detector. To respect the fixed dimension
in 0343's event descriptors, take the first four channels if a file has
more. Use that same convention for the loudest-channel overlap test.
Keep silence, song, unidentified and unreviewed time in detection.
Never move these files into the original audio cache. Verify archive
checksums and disjoint dates. Save the machine-only predictions before
matching with the reference. Use a fallback lossless decoder if needed
and document any change in handling.
