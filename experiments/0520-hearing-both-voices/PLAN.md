# 0520 · Hearing both voices

The single-sensor rule of 0518 often chose just one
bird even during annotated overlap. Test whether evidence
for the *weaker* of the two tags helps identify overlap.

* Development data are the two sessions in 0518. Collapse
  the two labels in an isolated overlap to their union,
  excluding groups of three or more. For each, compare to
  one single segment with closest log duration, without
  replacement in chronological overlap order within file.
  Calculate each tag's mean peak absolute room correlation
  across the first four microphones as in 0517. Score
  with the **smaller** of those two means. A higher score
  predicts the example with two birds. Credit ties half.
  Include sensor level and relative level as controls.
* Separately, in a third source with one pair and selected
  clean audio, take each manually marked two-voice interval
  that has at least 0.1 s on either side. Compare against
  a single-voice interval from the same pair, first using
  the same file when possible then matching duration in
  log seconds. Use each single at most once, favor duration
  matches within 20%, then nearest log length, filename and
  start. Omit windows that intersect the matched interval or
  a marked two-voice segment when selecting singles. Report
  the exact matched length differences, both singers, time
  shifts and sessions. The same pair occurs in the first
  analysis, so exclude any shared recording names before
  scoring. Use only the needed short excerpts.
* Target ≥75% choices in each of the first two files and
  ≥75% in the additional sample. Do not infer the natural
  rate of overlap from balanced questions. The labels
  themselves used sensors. Performance here cannot validate
  a method for independently identifying speakers from
  audio alone.

The ordered matching key for that sample is shared file
first, then falling within [0.8, 1.2] times the target
duration, then absolute log ratio and the lexical ties
above. Use confidence labels as supplied in the clean
tables. Exclude shared files from 0518 in both tables.
Omit repeated exact label rows. Use ±100 ms of padding
for filtering each excerpt separately.
