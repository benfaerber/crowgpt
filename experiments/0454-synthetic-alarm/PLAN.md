# 0454 · What does a bird do with a mixed alarm?

The wild fairy-wren study already demonstrated that manipulating
three acoustic features of a mobbing element could not fully
make it sound like an aerial alarm to a listener. The authors
found that the introductory hook and which original element
the call was built from mattered. They suggested four possible
additional features of the base. We have read these effects,
the groups and coding fields. Here ask about prediction.

## Which base clues travel across territories?

Use the full natural aerial elements and the measurements
**excluding the hook** on natural mobbing elements. Fit a
fixed logistic regression (C=1, standardizing training data)
with just bandwidth, frequency irregularity, aggregate
entropy and power uniformity. Balance classes, then territories
within class, then examples in cell. Leave each territory out
entirely. Check balanced accuracy on an individual element,
then average held-out probability within territory and type.
Where both labels are available, test whether the higher
average belongs to the aerial call. Target ≥80% balanced
accuracy at the territory level. Compare slope and peak,
each of the four proposed features singly, pairs, duration
and modulation rate. Repeat on full elements. The four
features were nominated in the original report based on
the same study so there is no independent test of discovery.

Audit the natural and synthetic endpoint measurements
separately. Test the two proposed variables also measured
on synthesized elements with related territories held out.
Full mobbing elements in that table include the hook.
There are no individual measurements of intermediate
elements in the file and no key matching a stimulus
exemplar to a response. Do not fabricate this link or
infer what acoustic values were preserved in a hybrid.

## Which treatment effects travel to another manipulation?

Use the four synthetic flags for flat slope, high peak,
absence of hook and base type. Try to predict the observed
immediate behavior of a **different territory on a different
treatment**. The fixed outcome is a fearful response, which
includes startle and freeze as well as flight, versus no
response or scanning. The base flag describes how the
stimulus was built. It is not derived by classifying a
sound from the playback.

* Score the six intermediate treatments only, 16 trials
  each. Exclude both natural calls and the control from
  model fitting. For each prediction train on the other
  synthetic treatments excluding the target territory
  across all experiments and all examples of the target
  stimulus type. Collapse case in territories as the
  original count was 22. Require focal identity to be
  disjoint too. Use fixed logistic regression with C=1
  on unscaled binary flags, no subject or experiment codes,
  and natural trial frequencies. Compare all four flags
  versus only the three manipulations, only base and hook,
  each single feature, simple majority of manipulations
  and training prevalence. Score probability by squared
  error, and give accuracy and balanced accuracy at 0.5.
* Primary criterion is **lower squared error** with four
  features than three, than training prevalence and than
  base alone, averaged across trials on the hybrids. Show
  predicted rates for each hybrid against observations.
  Repeat with treatment means weighted equally. Check how
  omitting a *combination* of cues differs from predicting
  from trials with the same flags on other territories.
* Report all treatment rates. Show the within-bird contrasts
  of the experiment where a mobbing element was changed on
  all three dimensions versus a synthetic aerial call.
  Score the three-flag ceiling on these two treatments,
  with the individual contrasts, order and one-sided sign
  reference. Verify trial order coding and substitutions.
  Conclusions are limited to these few manipulations. A
  prior result motivated this test, and each hybrid only
  occurred in one experiment.
