# 0430 · Can a contact call still identify a bird in another recording group?

The earlier rook voice test used different recording dates.
Another set of jackdaw recordings has **three** T codes, and
call-group and identity labels. All 67 calls labelled noisy
have T5. The 397 harmonic calls span T5, T6 and T7. The two
form words in the filenames do not exactly match these labels.
Use the deposited **table labels**. Do not equate the T codes
with known dates, or assume individual clips are independent.

## Specify after inspecting labels and example metadata, before scoring

* Verify every waveform against the archive, the two label
  tables, caller mapping and time codes. Check for identical
  digital signals, near copies by level-independent alignment,
  sample rates, channels, lengths and inaudible files. Report
  the complete contingency of label, T and caller.
* Primary. Take the six birds with harmonic calls in both T5
  and T6. Train on T5 harmonic calls with those six identities
  alone and predict the identity of each individual harmonic
  call in T6. Apply the unchanged 0343 recipe to these mono
  samples. Use BirdNET and the 96-band spectral summary, with
  training-only scaling and the same class weights and classifier.
  No filename, call length or label as separate inputs. Measure
  rank one accuracy averaged within each true bird and then
  equally over birds. Compare with all 720 assignments of the
  six test identities together. Seek ≥50% and upper-tail
  fraction ≤.05. Give top choices for the whole bundle per
  bird by mean probability and by a one-to-one assignment.
* Show the reverse direction, arbitrary call splits within these
  same cells, all three T holdouts using anyone with a reference
  in another T, an explicit score for birds with no reference,
  and the rule on each input block alone. Compare clip length,
  amplitude, 15 supplied acoustic parameters and a low band
  alone. No silent stretches outside the call are supplied.
* Ask a harder question. Use **only harmonic T6/T7** references
  for the eight birds with those calls. Seven also have T5\n  harmonic test calls. At T5, compare identity
  on noisy vs harmonic test calls from the same birds with both
  labels there. Report all cases, including one bird with only
  one noisy example. Check the smaller forced choice among just
  the four birds with shared labels, and give the score on
  the one bird with noisy calls but no harmonic references
  as zero in a separate all-eligible-test tally. Test the
  noisy side within T5 against T5 harmonic references too.
  Use the same approach for separate first and final portions
  of 75 ms if long enough. A duration-balanced, group-isolated
  analysis can follow if this shows a signal.
* The study already identified distinct variants and individuals
  within them. The new questions here concern generalization
  when the T group and, separately, the variant change. One
  population, the same recorder setup, noise-profile filtering,
  and only a few examples in several cells limit interpretation.
  No output is a claim that another bird hears the same cue.
