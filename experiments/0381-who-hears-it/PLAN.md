# 0381 · Can the waveform identify the listener?

Use exactly the treatment 17 comparisons and date blocks frozen
in [0380](../0380-which-listener/PLAN.md). This plan precedes both
the timing results and the audio retrieval for this group. Use
all 960 selected recordings. Check size and CRC, SHA-256, unique
primary windows, clipping and annotation bounds. No subsampling or
manual judgement of the audio.

## Test

Replace the duration rule with one ridge model per recipient pair,
held-out caller and date block. Use the same 250 ms log-mel pooled
means and standard deviations as [0375](../0375-before-a-bat-leaves/PLAN.md).
Fit the constant one on the differences, low ID minus high, no
intercept. Scale columns by uncentered RMS with floor 1e−8.
Mean squared loss plus one times squared coefficient norm, each
training comparison one vote. At test time choose the assignment
with positive fitted difference, splitting ties. Keep the 0380
five-example minimum, five blocks, and equal weight per recipient
pair. The model never sees the test caller or block.

Evaluate with 9,999 synchronized date sign reversals and 1,999
within-caller-day measurement permutations using all shared files
consistently. Refit on 2,000 sampled weeks with fold eligibility
fixed. Compare the primary score to 0380 duration on the identical
splits, with paired refitted week intervals. The main targets are
55% or higher, both null tests at .05, six pairs above half, the
week interval above half and a positive advantage over duration with
the week interval excluding zero. Include acoustic background and
timing checks in the interpretation regardless of the result.

## Diagnostics

- Same model on timing, level, timing and level together, first
  40 ms, first 100 ms, 100 ms before onset ending 20 ms clear.
  Require full pre-onset support in both files of a comparison for
  that control. Compare to the main method on the same subset.
- Spectra after subtracting the component linearly predictable
  from differences in timing and level. Fit this nuisance relation
  in the training partition with no intercept and scaled ridge
  penalty .01. Test whether timing and level might explain the result.
- Describe results restricting to gaps between 5 s and 30 min,
  strictly earlier training blocks, and each recipient omitted. Give
  scores per caller. Compare to predictions assigning the longer
  voice to the animal receiving more recorded interactions from
  other callers in training.
- All diagnostics are secondary. An accurate match in this small
  group is not enough to identify the acoustic source. Check the
  context and alternative explanations in 0380. No deployment.
